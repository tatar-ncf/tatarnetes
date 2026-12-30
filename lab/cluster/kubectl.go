package cluster

import (
	"errors"
	"fmt"
	"io"
	"slices"
	"strconv"
	"strings"
	"sync"
	"time"
)

// Kubectl is the client: it reads arguments the way kubectl does and writes
// what kubectl writes. ReadFile gives it the learner's manifests.
type Kubectl struct {
	Cluster  *Cluster
	ReadFile func(name string) ([]byte, error)
	// OnGet, when set, hears which resource was listed and where.
	OnGet func(plural, namespace string)

	mu sync.Mutex
}

// call is one invocation.
type call struct {
	*Kubectl
	args      []string // without flags; args[0] is the verb
	flags     map[string]string
	namespace string
	out, err  io.Writer
}

var errUsage = errors.New("usage")

// booleans are the flags without a value; every other flag takes one.
var booleans = []string{
	"-A", "--all-namespaces", "--no-headers", "--all", "--overwrite", "--show-labels", "-R", "--recursive", "--client",
	"--minify", "--raw", "--wait", "--now", "--force", "-w", "--watch",
}

var aliases = map[string]string{
	"-n": "--namespace", "-A": "--all-namespaces", "-o": "--output", "-l": "--selector", "-f": "--filename", "-w": "--watch", "-R": "--recursive",
}

const verbLabel = "label"

var verbs = map[string]func(*call) error{
	"get": (*call).get, "describe": (*call).describe, "apply": (*call).apply, "create": (*call).create, "delete": (*call).delete,
	"scale": (*call).scale, verbLabel: (*call).label, "annotate": (*call).annotate, "rollout": (*call).rollout, "set": (*call).setImage,
	"explain": (*call).explain, "config": (*call).config, "version": (*call).version,
}

// Run runs kubectl with the arguments after its name and returns the exit code.
func (k *Kubectl) Run(args []string, stdout, stderr io.Writer) int {
	k.mu.Lock()
	defer k.mu.Unlock()
	c := &call{Kubectl: k, flags: map[string]string{}, out: stdout, err: stderr}
	err := c.parse(args)
	if err == nil {
		run := verbs[c.args[0]]
		if run == nil {
			err = fmt.Errorf("the lab's cluster has no \"kubectl %s\"; it knows %s", c.args[0], strings.Join(sortedKeys(verbs), ", "))
		} else {
			err = run(c)
		}
	}
	return c.report(err)
}

func (c *call) report(err error) int {
	if err == nil {
		return 0
	}
	if joined, ok := err.(interface{ Unwrap() []error }); ok { // errors.Join: one line each
		for _, e := range joined.Unwrap() {
			c.report(e)
		}
		return 1
	}
	var api *apiError
	switch {
	case errors.As(err, &api):
		fmt.Fprintf(c.err, "Error from server (%s): %v\n", api.reason, err)
	case strings.HasPrefix(err.Error(), "The "):
		fmt.Fprintln(c.err, err)
	default:
		fmt.Fprintf(c.err, "error: %v\n", err)
	}
	return 1
}

func (c *call) parse(args []string) error {
	for i := 0; i < len(args); i++ {
		a := args[i]
		if len(a) < 2 || a[0] != '-' {
			c.args = append(c.args, a)
			continue
		}
		name, value, inline := strings.Cut(a, "=")
		if !strings.HasPrefix(a, "--") && len(a) > 2 && !inline {
			name, value, inline = a[:2], a[2:], true
		}
		if long, ok := aliases[name]; ok {
			name = long
		}
		switch {
		case inline:
		case slices.Contains(booleans, name):
			value = "true"
		case i+1 < len(args):
			i++
			value = args[i]
		default:
			return fmt.Errorf("flag needs an argument: %s", a)
		}
		c.flags[name] = value
	}
	if len(c.args) == 0 {
		return fmt.Errorf("%w: kubectl <verb> <resource> [name] [flags]", errUsage)
	}
	c.namespace = defaultSpace
	if ns := c.flags["--namespace"]; ns != "" {
		c.namespace = ns
	}
	return nil
}

func (c *call) on(flag string) bool { return c.flags[flag] == "true" }

// targets reads "TYPE NAME...", "TYPE/NAME ..." and "TYPE" with a selector.
func (c *call) targets(args []string) (k Kind, names []string, err error) {
	if len(args) == 0 {
		return k, nil, errors.New("you must specify the type of resource to get")
	}
	kind, _, slash := strings.Cut(args[0], "/")
	k, ok := findKind(kind)
	if !ok {
		return k, nil, fmt.Errorf("the server doesn't have a resource type %q", kind)
	}
	if !slash {
		return k, args[1:], nil
	}
	for _, a := range args {
		t, name, _ := strings.Cut(a, "/")
		if other, ok := findKind(t); !ok || other.Plural != k.Plural || name == "" {
			return k, nil, fmt.Errorf("there is no need to specify a resource type as a separate argument when passing arguments in resource/name form (e.g. '%s')", a)
		}
		names = append(names, name)
	}
	return k, names, nil
}

// find returns the named objects, or all that the selector matches; missing
// names become errors next to the objects that exist.
func (c *call) find(k Kind, names []string) (found []Object, err error) {
	ns := c.namespace
	if !k.Namespaced || c.on("--all-namespaces") {
		ns = ""
	}
	if len(names) > 0 {
		var errs []error
		for _, n := range names {
			if o := c.Cluster.Get(k.Plural, ns, n); o != nil {
				found = append(found, o)
			} else {
				errs = append(errs, notFound(k, n))
			}
		}
		return found, errors.Join(errs...)
	}
	sel, err := parseSelector(c.flags["--selector"])
	if err != nil {
		return nil, err
	}
	for _, o := range c.Cluster.List(k.Plural, ns) {
		if sel.matches(o.labels()) && fieldsMatch(o, c.flags["--field-selector"]) {
			found = append(found, o)
		}
	}
	return found, nil
}

func fieldsMatch(o Object, sel string) bool {
	if sel == "" {
		return true
	}
	for term := range strings.SplitSeq(sel, ",") {
		path, want, _ := strings.Cut(strings.Replace(term, "==", "=", 1), "=")
		if fmt.Sprint(o.get(strings.Split(path, ".")...)) != want {
			return false
		}
	}
	return true
}

func (c *call) warn(warnings []string) {
	for _, w := range warnings {
		fmt.Fprintf(c.err, "Warning: %s\n", w)
	}
}

// change sends one change through admission and stores it when it is allowed.
// edit works on a copy; a nil result of edit deletes the object.
func (c *call) change(k Kind, o Object, edit func(Object) Object) error {
	next := edit(clone(o))
	op := "UPDATE"
	if next == nil {
		op = "DELETE"
	}
	warnings, err := c.Cluster.admit(request{
		user: User, op: op, plural: k.Plural, namespace: o.namespace(), name: o.name(), old: o, new: next,
	})
	if err != nil {
		return err
	}
	c.warn(warnings)
	if next == nil {
		c.Cluster.cascade(k.Plural, o)
	} else {
		if string(next.spec()) != string(o.spec()) {
			next.set(int64(o.num(fMetadata, "generation")+1), fMetadata, "generation")
		}
		c.Cluster.put(k.Plural, next)
	}
	c.Cluster.reconcile()
	return nil
}

func (o Object) spec() []byte { return Object{fSpec: o[fSpec]}.json() }

// cascade deletes an object and what it owns or contains.
func (c *Cluster) cascade(plural string, o Object) {
	c.remove(plural, o)
	for _, k := range kinds {
		for _, dep := range c.List(k.Plural, "") {
			inside := plural == kNamespaces && dep.namespace() == o.name() && k.Namespaced
			if owner(dep) == o.uid() || inside {
				c.cascade(k.Plural, dep)
			}
		}
	}
}

func (c *call) delete() error {
	if f := c.flags["--filename"]; f != "" {
		return c.eachDocument(f, func(k Kind, o Object) error { return c.deleteOne(k, o.name()) })
	}
	k, names, err := c.targets(c.args[1:])
	if err != nil {
		return err
	}
	if len(names) == 0 && c.flags["--selector"] == "" && !c.on("--all") {
		return errors.New("resource(s) were provided, but no name was specified")
	}
	if len(names) == 0 {
		found, err := c.find(k, nil)
		if err != nil {
			return err
		}
		for _, o := range found {
			names = append(names, o.name())
		}
	}
	var errs []error
	for _, n := range names {
		errs = append(errs, c.deleteOne(k, n))
	}
	return errors.Join(errs...)
}

func (c *call) deleteOne(k Kind, name string) error {
	o := c.Cluster.Get(k.Plural, c.namespace, name)
	if o == nil {
		return notFound(k, name)
	}
	if err := c.change(k, o, func(Object) Object { return nil }); err != nil {
		return err
	}
	from := ""
	if k.Namespaced {
		from = " from " + o.namespace() + " namespace"
	}
	fmt.Fprintf(c.out, "%s %q deleted%s\n", k.ref(), name, from)
	return nil
}

var scalable = []string{kDeployments, kReplicaSets}

func (c *call) scale() error {
	n, err := strconv.Atoi(c.flags["--replicas"])
	if err != nil || n < 0 {
		return errors.New("the --replicas=COUNT flag is required, and COUNT must be greater than or equal to 0")
	}
	k, names, err := c.targets(c.args[1:])
	if err != nil {
		return err
	}
	if !slices.Contains(scalable, k.Plural) {
		return fmt.Errorf("cannot scale %s", k.qualified())
	}
	found, err := c.find(k, names)
	errs := []error{err}
	for _, o := range found {
		// The scale subresource carries only the number, as an
		// autoscaling/v1 Scale; the freeze reads the parent for the rest.
		scale := Object{
			fAPIVersion: "autoscaling/v1", fKind: "Scale",
			fMetadata: map[string]any{fName: o.name(), fNamespace: o.namespace()}, fSpec: map[string]any{fReplicas: int64(n)},
		}
		warnings, err := c.Cluster.admit(request{
			user: User, op: "UPDATE", plural: k.Plural, sub: "scale", namespace: o.namespace(), name: o.name(), new: scale,
		})
		if err != nil {
			errs = append(errs, err)
			continue
		}
		c.warn(warnings)
		o.set(int64(n), fSpec, fReplicas)
		o.set(int64(o.num(fMetadata, "generation")+1), fMetadata, "generation")
		c.Cluster.put(k.Plural, o)
		c.Cluster.reconcile()
		fmt.Fprintf(c.out, "%s/%s scaled\n", k.ref(), o.name())
	}
	return errors.Join(errs...)
}

func (c *call) label() error    { return c.mark(verbLabel, fLabels, "labeled") }
func (c *call) annotate() error { return c.mark("annotation", fAnnotations, "annotated") }

// mark sets (k=v) and removes (k-) labels or annotations.
func (c *call) mark(noun, field, done string) error {
	var objects []string
	set, unset := map[string]string{}, []string{}
	for _, a := range c.args[1:] {
		switch k, v, ok := strings.Cut(a, "="); {
		case ok:
			set[k] = v
		case strings.HasSuffix(a, "-") && len(objects) > 0:
			unset = append(unset, strings.TrimSuffix(a, "-"))
		default:
			objects = append(objects, a)
		}
	}
	if len(set)+len(unset) == 0 {
		return fmt.Errorf("at least one %s update is required", noun)
	}
	k, names, err := c.targets(objects)
	if err != nil {
		return err
	}
	if len(names) == 0 && c.flags["--selector"] == "" && !c.on("--all") {
		return errors.New("resource(s) were provided, but no name was specified")
	}
	found, err := c.find(k, names)
	errs := []error{err}
	for _, o := range found {
		errs = append(errs, c.markOne(k, o, noun, field, done, set, unset))
	}
	return errors.Join(errs...)
}

//nolint:revive // argument-limit: the words of kubectl label and kubectl annotate
func (c *call) markOne(k Kind, o Object, noun, field, done string, set map[string]string, unset []string) error {
	have := stringMap(o.get(fMetadata, field))
	for _, key := range sortedKeys(set) {
		if old, ok := have[key]; ok && old != set[key] && !c.on("--overwrite") {
			if noun == verbLabel {
				return fmt.Errorf("'%s' already has a value (%s), and --overwrite is false", key, old)
			}
			return fmt.Errorf("--overwrite is false but found the following declared annotation(s): '%s' already has a value (%s)", key, old)
		}
	}
	err := c.change(k, o, func(n Object) Object {
		for key, v := range set {
			n.set(v, fMetadata, field, key)
		}
		for _, key := range unset {
			n.del(fMetadata, field, key)
		}
		return n
	})
	if err != nil {
		return err
	}
	if len(set) == 0 && noun == verbLabel {
		done = "unlabeled"
	}
	fmt.Fprintf(c.out, "%s/%s %s\n", k.ref(), o.name(), done)
	return nil
}

func (c *call) rollout() error {
	if len(c.args) < 2 {
		return errors.New("rollout needs a subcommand: restart or status")
	}
	k, names, err := c.targets(c.args[2:])
	if err != nil {
		return err
	}
	if k.Plural != kDeployments {
		return fmt.Errorf("the lab's cluster rolls out deployments, not %s", k.Plural)
	}
	found, err := c.find(k, names)
	errs := []error{err}
	for _, o := range found {
		switch c.args[1] {
		case "restart":
			errs = append(errs, c.restart(k, o))
		case fStatus:
			errs = append(errs, c.status(o))
		default:
			return fmt.Errorf("the lab's cluster has no \"kubectl rollout %s\"", c.args[1])
		}
	}
	return errors.Join(errs...)
}

func (c *call) restart(k Kind, o Object) error {
	err := c.change(k, o, func(n Object) Object {
		n.set(stamp(c.Cluster.now), fSpec, fTemplate, fMetadata, fAnnotations, restartedKey)
		return n
	})
	if err != nil {
		return fmt.Errorf("failed to patch: %w", err)
	}
	fmt.Fprintf(c.out, "%s/%s restarted\n", k.ref(), o.name())
	return nil
}

func (c *call) status(o Object) error {
	limit := c.Cluster.now.Add(10 * time.Minute)
	for !c.Cluster.Settled(o.namespace(), o.name()) {
		if c.Cluster.now.After(limit) {
			return errors.New("timed out waiting for the condition")
		}
		d := c.Cluster.Get(kDeployments, o.namespace(), o.name())
		if ready := d.num(fStatus, "updatedReplicas"); ready < d.num(fSpec, fReplicas) {
			fmt.Fprintf(c.out, "Waiting for deployment %q rollout to finish: %d out of %d new replicas have been updated...\n", o.name(), ready, d.num(fSpec, fReplicas))
		} else {
			fmt.Fprintf(c.out, "Waiting for deployment %q rollout to finish: %d of %d updated replicas are available...\n", o.name(), d.num(fStatus, "availableReplicas"), d.num(fSpec, fReplicas))
		}
		c.Cluster.Advance(5 * time.Second)
	}
	fmt.Fprintf(c.out, "deployment %q successfully rolled out\n", o.name())
	return nil
}

func (c *call) setImage() error {
	if len(c.args) < 4 || c.args[1] != fImage {
		return errors.New("the lab's cluster knows kubectl set image deployment/NAME CONTAINER=IMAGE")
	}
	var objects, images []string
	for _, a := range c.args[2:] {
		if strings.Contains(a, "=") {
			images = append(images, a)
		} else {
			objects = append(objects, a)
		}
	}
	k, names, err := c.targets(objects)
	if err != nil {
		return err
	}
	found, err := c.find(k, names)
	errs := []error{err}
	for _, o := range found {
		err := c.change(k, o, func(n Object) Object { return withImages(n, images) })
		if err != nil {
			errs = append(errs, fmt.Errorf("failed to patch image update to pod template: %w", err))
			continue
		}
		fmt.Fprintf(c.out, "%s/%s image updated\n", k.ref(), o.name())
	}
	return errors.Join(errs...)
}

func (c *call) explain() error {
	if len(c.args) != 2 {
		return errors.New("you must specify the type of resource to explain")
	}
	if c.on("--recursive") {
		return errors.New("the lab's cluster explains one level at a time, without --recursive")
	}
	api, err := loadSchema()
	if err != nil {
		return err
	}
	text, err := api.explain(c.args[1])
	if err != nil {
		return err
	}
	_, err = io.WriteString(c.out, text)
	return err //nolint:wrapcheck // the terminal went away
}

// config answers the two questions ayda asks about the kubeconfig.
func (c *call) config() error {
	switch strings.Join(c.args[1:], " ") {
	case "current-context":
		fmt.Fprintln(c.out, "kazan")
	case "view":
		if c.flags["--output"] != "" {
			fmt.Fprint(c.out, c.flags["--namespace"])
			return nil
		}
		fmt.Fprintln(c.out, "apiVersion: v1\nkind: Config\ncurrent-context: kazan\ncontexts:\n- name: kazan\n  context: {cluster: kazan, user: "+User+"}")
	default:
		return errors.New("the lab's cluster knows kubectl config current-context and view")
	}
	return nil
}

func (c *call) version() error {
	fmt.Fprintln(c.out, "Client Version: v1.38.0")
	if !c.on("--client") {
		fmt.Fprintln(c.out, "Server Version: v1.38.0")
	}
	return nil
}

// withImages sets container images from CONTAINER=IMAGE pairs.
func withImages(d Object, images []string) Object {
	template, _ := d.get(fSpec, fTemplate).(map[string]any)
	for _, ct := range containers(template) {
		for _, i := range images {
			if name, image, _ := strings.Cut(i, "="); name == ct.str(fName) || name == "*" {
				ct[fImage] = image
			}
		}
	}
	return d
}
