package cluster

import (
	"bytes"
	"errors"
	"fmt"
	"strings"
)

// eachDocument reads a manifest and hands over its objects one by one.
func (c *call) eachDocument(file string, do func(Kind, Object) error) error {
	raw, err := c.ReadFile(file)
	if err != nil {
		return fmt.Errorf("the path %q does not exist", file)
	}
	var errs []error
	seen := false
	for doc := range bytes.SplitSeq(append([]byte("\n"), raw...), []byte("\n---")) {
		if strings.TrimSpace(string(doc)) == "" {
			continue
		}
		o, err := decode(doc)
		if err != nil {
			errs = append(errs, fmt.Errorf("error parsing %s: %w", file, err))
			continue
		}
		if o == nil {
			continue
		}
		seen = true
		errs = append(errs, c.withKind(file, o, do))
	}
	if !seen && errors.Join(errs...) == nil {
		return fmt.Errorf("no objects passed to %s", c.args[0])
	}
	return errors.Join(errs...)
}

func (c *call) withKind(file string, o Object, do func(Kind, Object) error) error {
	k, ok := findKind(o.str(fKind))
	if !ok || o.str(fAPIVersion) != k.apiVersion() {
		return fmt.Errorf("resource mapping not found for name: %q namespace: %q from %q: no matches for kind %q in version %q",
			o.name(), o.namespace(), file, o.str(fKind), o.str(fAPIVersion))
	}
	if o.name() == "" {
		return fmt.Errorf("error when retrieving current configuration of %q: resource name may not be empty", file)
	}
	switch ns := o.namespace(); {
	case !k.Namespaced:
		o.del(fMetadata, fNamespace)
	case ns == "":
		o.set(c.namespace, fMetadata, fNamespace)
	case c.flags["--namespace"] != "" && ns != c.namespace:
		return fmt.Errorf("the namespace from the provided object %q does not match the namespace %q. You must pass '--namespace=%s' to perform this operation.", ns, c.namespace, ns) //nolint:revive,staticcheck // kubectl's words
	default:
		c.namespace = ns
	}
	return do(k, o)
}

func (c *call) apply() error {
	file := c.flags["--filename"]
	if file == "" {
		return errors.New("must specify one of -f and -k")
	}
	return c.eachDocument(file, func(k Kind, o Object) error { return c.applyOne(file, k, o) })
}

func (c *call) applyOne(file string, k Kind, o Object) error {
	applied := clone(o)
	have := c.Cluster.Get(k.Plural, o.namespace(), o.name())
	if have == nil {
		o.set(string(applied.json())+"\n", fMetadata, fAnnotations, lastAppliedKV)
		return c.createObject(file, k, o)
	}
	if err := c.check(k, o); err != nil {
		return fmt.Errorf("error when applying patch for: %q: error when patching %q: %w", file, file, err)
	}
	before := Object{}
	if last := have.Annotation(lastAppliedKV); last != "" {
		if b, err := fromJSON([]byte(last)); err == nil {
			before = b
		}
	}
	verb := "configured"
	if string(before.json()) == string(applied.json()) {
		verb = "unchanged"
	} else if err := c.change(k, have, func(n Object) Object {
		merge(n, before, applied)
		n.set(string(applied.json())+"\n", fMetadata, fAnnotations, lastAppliedKV)
		return n
	}); err != nil {
		return fmt.Errorf("error when applying patch for: %q: error when patching %q: %w", file, file, err)
	}
	fmt.Fprintf(c.out, "%s/%s %s\n", k.ref(), o.name(), verb)
	return nil
}

// merge is the three-way merge of kubectl apply: fields that left the manifest
// go away, the manifest's fields win, the rest stays. Lists are replaced whole.
func merge(have, before, next map[string]any) {
	for k := range before {
		if _, ok := next[k]; !ok {
			delete(have, k)
		}
	}
	for k, v := range next {
		n, isMap := v.(map[string]any)
		h, hasMap := have[k].(map[string]any)
		if isMap && hasMap {
			b, _ := before[k].(map[string]any)
			merge(h, b, n)
			continue
		}
		have[k] = clone(v)
	}
}

// createObject checks, defaults, admits and stores a new object.
func (c *call) createObject(file string, k Kind, o Object) error {
	at := func(err error) error {
		if file == "" {
			return err
		}
		return fmt.Errorf("error when creating %q: %w", file, err)
	}
	if k.Namespaced && c.Cluster.Get(kNamespaces, "", o.namespace()) == nil {
		ns, _ := findKind(kNamespaces)
		return at(notFound(ns, o.namespace()))
	}
	if err := c.check(k, o); err != nil {
		return at(err)
	}
	defaults(k, o)
	warnings, err := c.Cluster.admit(request{user: User, op: "CREATE", plural: k.Plural, namespace: o.namespace(), name: o.name(), new: o})
	if err != nil {
		return at(err)
	}
	c.warn(warnings)
	if k.Plural == kServices && o.str(fSpec, "clusterIP") == "" {
		c.Cluster.serial++
		o.set(fmt.Sprintf("10.96.7.%d", c.Cluster.serial%250+2), fSpec, "clusterIP")
	}
	c.Cluster.put(k.Plural, o)
	c.Cluster.reconcile()
	fmt.Fprintf(c.out, "%s/%s created\n", k.ref(), o.name())
	return nil
}

// check is the validation of the API server that a learner meets: unknown
// fields, and a deployment whose parts do not fit together.
func (c *call) check(k Kind, o Object) error {
	api, err := loadSchema()
	if err != nil {
		return err
	}
	if unknown := api.unknownFields(k.Plural, o); len(unknown) > 0 {
		return &apiError{"BadRequest", fmt.Sprintf("%s in version \"v1\" cannot be handled as a %s: strict decoding error: %s",
			k.Kind, k.Kind, strings.Join(unknown, ", "))}
	}
	if k.Plural != kDeployments {
		return nil
	}
	problem := ""
	match := stringMap(o.get(fSpec, "selector", "matchLabels"))
	template, _ := o.get(fSpec, fTemplate).(map[string]any)
	switch {
	case len(match) == 0:
		problem = "spec.selector: Required value"
	case !covers(match, Object(template).labels()):
		problem = "spec.template.metadata.labels: Invalid value: `selector` does not match template `labels`"
	case len(containers(template)) == 0:
		problem = "spec.template.spec.containers: Required value"
	}
	for i, ct := range containers(template) {
		for _, field := range []string{fName, fImage} {
			if ct.str(field) == "" && problem == "" {
				problem = fmt.Sprintf("spec.template.spec.containers[%d].%s: Required value", i, field)
			}
		}
	}
	if problem != "" {
		return fmt.Errorf("The Deployment %q is invalid: %s", o.name(), problem) //nolint:staticcheck // the API server's words
	}
	return nil
}

func defaults(k Kind, o Object) {
	set := func(v any, path ...string) {
		if o.get(path...) == nil {
			o.set(v, path...)
		}
	}
	switch k.Plural {
	case kDeployments:
		set(int64(1), fSpec, fReplicas)
		set("RollingUpdate", fSpec, "strategy", "type")
		set("25%", fSpec, "strategy", "rollingUpdate", "maxSurge")
		set("25%", fSpec, "strategy", "rollingUpdate", "maxUnavailable")
	case kServices:
		set("ClusterIP", fSpec, "type")
	}
}

func (c *call) create() error {
	if f := c.flags["--filename"]; f != "" {
		return c.eachDocument(f, func(k Kind, o Object) error {
			if c.Cluster.Get(k.Plural, o.namespace(), o.name()) != nil {
				return fmt.Errorf("error when creating %q: %w", f, &apiError{"AlreadyExists", fmt.Sprintf("%s %q already exists", k.qualified(), o.name())})
			}
			return c.createObject(f, k, o)
		})
	}
	if len(c.args) < 3 {
		return errors.New("must specify one of -f and -k, or a type and a name")
	}
	k, ok := findKind(c.args[1])
	if !ok {
		return fmt.Errorf("the server doesn't have a resource type %q", c.args[1])
	}
	name := c.args[2]
	o := Object{fAPIVersion: k.apiVersion(), fKind: k.Kind, fMetadata: map[string]any{fName: name}}
	if k.Namespaced {
		o.set(c.namespace, fMetadata, fNamespace)
	}
	switch k.Plural {
	case kNamespaces:
	case kConfigMaps:
		if key, v, ok := strings.Cut(c.flags["--from-literal"], "="); ok {
			o.set(v, "data", key)
		}
	case kDeployments:
		if c.flags["--image"] == "" {
			return errors.New("required flag(s) \"image\" not set")
		}
		o[fSpec] = deploymentSpec(name, c.flags["--image"], max(1, atoi(c.flags["--replicas"])))
		o.set(name, fMetadata, fLabels, "app")
	default:
		return fmt.Errorf("the lab's cluster creates a %s from a manifest: create -f", strings.ToLower(k.Kind))
	}
	if c.Cluster.Get(k.Plural, o.namespace(), name) != nil {
		return &apiError{"AlreadyExists", fmt.Sprintf("%s %q already exists", k.qualified(), name)}
	}
	return c.createObject("", k, o)
}

func deploymentSpec(name, image string, replicas int) map[string]any {
	labels := func() map[string]any { return map[string]any{"app": name} }
	return map[string]any{
		fReplicas: int64(replicas), "selector": map[string]any{"matchLabels": labels()},
		fTemplate: map[string]any{
			fMetadata: map[string]any{fLabels: labels()},
			fSpec:     map[string]any{"containers": []any{map[string]any{fName: name, fImage: image}}},
		},
	}
}
