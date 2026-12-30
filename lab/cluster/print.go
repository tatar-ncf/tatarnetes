package cluster

import (
	"bytes"
	"encoding/json"
	"fmt"
	"io"
	"strconv"
	"strings"
	"text/tabwriter"
	"time"

	"k8s.io/client-go/util/jsonpath"
	"sigs.k8s.io/yaml"
)

const outYAML = "yaml"

func (c *call) get() error {
	if len(c.args) > 1 && (c.args[1] == "all" || strings.Contains(c.args[1], ",")) {
		return c.getMany(c.args[1])
	}
	k, names, err := c.targets(c.args[1:])
	if err != nil {
		return err
	}
	found, missing := c.find(k, names)
	if c.OnGet != nil {
		c.OnGet(k.Plural, c.namespace)
	}
	if len(found) == 0 && missing == nil {
		return c.nothing()
	}
	if len(found) > 0 {
		if err := c.show(k, found, target(found, len(names)), ""); err != nil {
			return err
		}
	}
	return missing
}

func (c *call) nothing() error {
	switch out := c.flags["--output"]; {
	case out == "json" || out == outYAML:
		return c.showObject(Object{fAPIVersion: "v1", "items": []any{}, fKind: "List"})
	case strings.HasPrefix(out, "jsonpath"), c.on("--all-namespaces"):
		if out == "" {
			fmt.Fprintln(c.err, "No resources found")
		}
	default:
		fmt.Fprintf(c.err, "No resources found in %s namespace.\n", c.namespace)
	}
	return nil
}

func (c *call) getMany(list string) error {
	if list == "all" {
		list = "pods,services,deployments,replicasets"
	}
	first := true
	for name := range strings.SplitSeq(list, ",") {
		k, ok := findKind(name)
		if !ok {
			return fmt.Errorf("the server doesn't have a resource type %q", name)
		}
		found, err := c.find(k, nil)
		if err != nil {
			return err
		}
		if len(found) == 0 {
			continue
		}
		if !first && c.flags["--output"] == "" {
			fmt.Fprintln(c.out)
		}
		first = false
		if err := c.show(k, found, asList(found), k.ref()+"/"); err != nil {
			return err
		}
	}
	if first {
		return c.nothing()
	}
	return nil
}

func (c *call) show(k Kind, found []Object, whole Object, prefix string) error {
	switch out := c.flags["--output"]; {
	case out == "" || out == "wide":
		c.table(k, found, prefix)
	case out == fName:
		for _, o := range found {
			fmt.Fprintf(c.out, "%s/%s\n", k.ref(), o.name())
		}
	case strings.HasPrefix(out, "custom-columns="):
		return c.customColumns(strings.TrimPrefix(out, "custom-columns="), found)
	case strings.HasPrefix(out, "jsonpath="):
		return c.jsonPath(strings.TrimPrefix(out, "jsonpath="), map[string]any(whole))
	case out == "json" || out == outYAML:
		return c.showObject(whole)
	default:
		return fmt.Errorf("unable to match a printer suitable for the output format %q, allowed formats are: custom-columns,json,jsonpath,name,wide,yaml", out)
	}
	return nil
}

// target is what json, yaml and jsonpath print: the object that was named, or a
// list.
func target(found []Object, named int) Object {
	if named == 1 {
		return found[0]
	}
	return asList(found)
}

func asList(found []Object) Object {
	items := make([]any, len(found))
	for i, o := range found {
		items[i] = map[string]any(o)
	}
	return Object{fAPIVersion: "v1", "items": items, fKind: "List", fMetadata: map[string]any{"resourceVersion": ""}}
}

func (c *call) showObject(o Object) error {
	j := o.json()
	if c.flags["--output"] == outYAML {
		y, err := yaml.JSONToYAML(j)
		if err != nil {
			return fmt.Errorf("yaml: %w", err)
		}
		_, err = c.out.Write(y)
		return err //nolint:wrapcheck // the terminal went away
	}
	var pretty bytes.Buffer
	if err := json.Indent(&pretty, j, "", "    "); err != nil {
		return fmt.Errorf("json: %w", err)
	}
	fmt.Fprintln(c.out, pretty.String())
	return nil
}

func (c *call) jsonPath(expr string, whole any) error {
	p := jsonpath.New("lab").AllowMissingKeys(true)
	if err := p.Parse(expr); err != nil {
		return fmt.Errorf("error parsing jsonpath %s, %w", expr, err)
	}
	return p.Execute(c.out, whole) //nolint:wrapcheck // kubectl prints it as it is
}

// customColumns is -o custom-columns=NAME:PATH,...: the format ayda reads the
// race of deployments with.
func (c *call) customColumns(spec string, found []Object) error {
	var heads []string
	var paths []*jsonpath.JSONPath
	for _, col := range splitColumns(spec) {
		head, expr, ok := strings.Cut(col, ":")
		if !ok {
			return fmt.Errorf("unexpected custom-columns spec: %s, expected <header>:<json-path-expr>", col)
		}
		p := jsonpath.New(head).AllowMissingKeys(true)
		if err := p.Parse("{" + expr + "}"); err != nil {
			return fmt.Errorf("error parsing jsonpath %s, %w", expr, err)
		}
		heads, paths = append(heads, head), append(paths, p)
	}
	w := newTable(c.out)
	if !c.on("--no-headers") {
		fmt.Fprintln(w, strings.Join(heads, "\t"))
	}
	for _, o := range found {
		cells := make([]string, len(paths))
		for i, p := range paths {
			var err error
			if cells[i], err = cell(p, o); err != nil {
				return err
			}
		}
		fmt.Fprintln(w, strings.Join(cells, "\t"))
	}
	return w.Flush() //nolint:wrapcheck // the terminal went away
}

func cell(p *jsonpath.JSONPath, o Object) (string, error) {
	results, err := p.FindResults(map[string]any(o))
	if err != nil {
		return "", fmt.Errorf("custom-columns: %w", err)
	}
	var values []string
	for _, r := range results {
		for _, v := range r {
			values = append(values, fmt.Sprint(v.Interface()))
		}
	}
	if len(values) == 0 {
		return none, nil
	}
	return strings.Join(values, ","), nil
}

// splitColumns cuts at commas outside of [...], where a filter may have one.
func splitColumns(spec string) []string {
	var out []string
	depth, from := 0, 0
	for i, r := range spec {
		switch {
		case r == '[':
			depth++
		case r == ']':
			depth--
		case r == ',' && depth == 0:
			out = append(out, spec[from:i])
			from = i + 1
		}
	}
	return append(out, spec[from:])
}

func newTable(w io.Writer) *tabwriter.Writer { return tabwriter.NewWriter(w, 6, 4, 3, ' ', 0) }

// columns are the tables of kubectl get, per kind.
var columns = map[string]struct {
	heads string
	row   func(c *Cluster, o Object) []string
}{
	kPods: {"READY STATUS RESTARTS AGE", func(c *Cluster, o Object) []string {
		return []string{readyCount(o), podStatus(o), "0", c.age(o)}
	}},
	kDeployments: {"READY UP-TO-DATE AVAILABLE AGE", func(c *Cluster, o Object) []string {
		n := func(k string) string { return strconv.Itoa(o.num(fStatus, k)) }
		return []string{n(fReadyReplicas) + "/" + strconv.Itoa(o.num(fSpec, fReplicas)), n("updatedReplicas"), n("availableReplicas"), c.age(o)}
	}},
	kReplicaSets: {"DESIRED CURRENT READY AGE", func(c *Cluster, o Object) []string {
		return []string{strconv.Itoa(o.num(fSpec, fReplicas)), strconv.Itoa(o.num(fStatus, fReplicas)), strconv.Itoa(o.num(fStatus, fReadyReplicas)), c.age(o)}
	}},
	kServices: {"TYPE CLUSTER-IP EXTERNAL-IP PORT(S) AGE", func(c *Cluster, o Object) []string {
		var ports []string
		for _, p := range o.list(fSpec, "ports") {
			m, _ := p.(map[string]any)
			ports = append(ports, strconv.Itoa(Object(m).num("port"))+"/TCP")
		}
		return []string{o.str(fSpec, fType), o.str(fSpec, "clusterIP"), none, strings.Join(ports, ","), c.age(o)}
	}},
	kConfigMaps: {"DATA AGE", func(c *Cluster, o Object) []string {
		return []string{strconv.Itoa(len(stringMap(o["data"]))), c.age(o)}
	}},
	kNamespaces: {"STATUS AGE", func(c *Cluster, o Object) []string { return []string{o.str(fStatus, "phase"), c.age(o)} }},
	kNodes: {"STATUS ROLES AGE VERSION", func(c *Cluster, o Object) []string {
		return []string{condReady, none, c.age(o), o.str(fStatus, "nodeInfo", "kubeletVersion")}
	}},
}

func (c *call) table(k Kind, found []Object, prefix string) {
	w := newTable(c.out)
	head, row := "NAME ", func(o Object) []string {
		return append([]string{prefix + o.name()}, columns[k.Plural].row(c.Cluster, o)...)
	}
	heads := columns[k.Plural].heads
	if k.Plural == kEvents {
		head, heads = "", "LAST_SEEN TYPE REASON OBJECT MESSAGE"
		row = func(o Object) []string {
			obj := strings.ToLower(o.str("involvedObject", fKind)) + "/" + o.str("involvedObject", fName)
			return []string{human(c.Cluster.now.Sub(parseTime(o.str("lastTimestamp")))), o.str(fType), o.str("reason"), obj, o.str("message")}
		}
	}
	titles := strings.Fields(head + heads)
	all := c.on("--all-namespaces") && k.Namespaced
	if all {
		titles = append([]string{"NAMESPACE"}, titles...)
	}
	if c.on("--show-labels") {
		titles = append(titles, "LABELS")
	}
	if !c.on("--no-headers") {
		fmt.Fprintln(w, strings.ReplaceAll(strings.Join(titles, "\t"), "_", " "))
	}
	for _, o := range found {
		cells := row(o)
		if all {
			cells = append([]string{o.namespace()}, cells...)
		}
		if c.on("--show-labels") {
			cells = append(cells, joinPairs(o.labels(), ","))
		}
		fmt.Fprintln(w, strings.Join(cells, "\t"))
	}
	_ = w.Flush()
}

func readyCount(pod Object) string {
	n, all := 0, pod.list(fSpec, "containers")
	for _, s := range pod.list(fStatus, "containerStatuses") {
		if m, _ := s.(map[string]any); m["ready"] == true {
			n++
		}
	}
	return fmt.Sprintf("%d/%d", n, len(all))
}

func podStatus(pod Object) string {
	if pod.str(fStatus, "phase") == phasePending && pod.str(fSpec, "nodeName") != "" {
		return "ContainerCreating"
	}
	return pod.str(fStatus, "phase")
}

func (c *Cluster) age(o Object) string { return human(c.now.Sub(o.created())) }

// human is a duration the way kubectl shows an age.
func human(d time.Duration) string {
	s := int(d.Seconds())
	switch {
	case s < 0:
		return "0s"
	case s < 120:
		return fmt.Sprintf("%ds", s)
	case s < 600:
		if s%60 == 0 {
			return fmt.Sprintf("%dm", s/60)
		}
		return fmt.Sprintf("%dm%ds", s/60, s%60)
	case s < 3*3600:
		return fmt.Sprintf("%dm", s/60)
	case s < 48*3600:
		return fmt.Sprintf("%dh", s/3600)
	}
	return fmt.Sprintf("%dd", s/86400)
}

func (c *call) describe() error {
	k, names, err := c.targets(c.args[1:])
	if err != nil {
		return err
	}
	found, missing := c.find(k, names)
	for i, o := range found {
		if i > 0 {
			fmt.Fprint(c.out, "\n\n")
		}
		c.describeOne(k, o)
	}
	return missing
}

func (c *call) describeOne(k Kind, o Object) {
	w := tabwriter.NewWriter(c.out, 0, 8, 2, ' ', 0)
	fmt.Fprintf(w, "Name:\t%s\n", o.name())
	if k.Namespaced {
		fmt.Fprintf(w, "Namespace:\t%s\n", o.namespace())
	}
	fmt.Fprintf(w, "CreationTimestamp:\t%s\n", o.created().Format(time.RFC1123Z))
	fmt.Fprintf(w, "Labels:\t%s\n", joinPairs(o.labels(), "\n\t"))
	notes := o.annotations()
	delete(notes, lastAppliedKV)
	fmt.Fprintf(w, "Annotations:\t%s\n", strings.ReplaceAll(joinPairs(notes, "\n\t"), "=", ": "))
	pod := o
	switch k.Plural {
	case kDeployments:
		fmt.Fprintf(w, "Selector:\t%s\n", joinPairs(stringMap(o.get(fSpec, "selector", "matchLabels")), ","))
		fmt.Fprintf(w, "Replicas:\t%d desired | %d updated | %d total | %d available | %d unavailable\n", o.num(fSpec, fReplicas),
			o.num(fStatus, "updatedReplicas"), o.num(fStatus, fReplicas), o.num(fStatus, "availableReplicas"), o.num(fStatus, "unavailableReplicas"))
		pod, _ = o.get(fSpec, fTemplate).(map[string]any)
	case kPods:
		fmt.Fprintf(w, "Node:\t%s\nStatus:\t%s\nIP:\t%s\n", o.str(fSpec, "nodeName"), o.str(fStatus, "phase"), o.str(fStatus, "podIP"))
	}
	_ = w.Flush()
	if cts := containers(pod); len(cts) > 0 {
		fmt.Fprintln(c.out, "Containers:")
		for _, ct := range cts {
			fmt.Fprintf(c.out, "   %s:\n    Image:      %s\n", ct.str(fName), ct.str(fImage))
			if ct.get("readinessProbe") != nil {
				fmt.Fprintf(c.out, "    Readiness:  http-get http://:%d%s delay=%ds\n", ct.num("readinessProbe", "httpGet", "port"),
					ct.str("readinessProbe", "httpGet", "path"), ct.num("readinessProbe", "initialDelaySeconds"))
			}
		}
	}
	c.describeEvents(o)
}

func (c *call) describeEvents(o Object) {
	var rows []string
	for _, e := range c.Cluster.List(kEvents, o.namespace()) {
		if e.str("involvedObject", "uid") == o.uid() {
			rows = append(rows, fmt.Sprintf("  %s\t%s\t%s\t%s\t%s", e.str(fType), e.str("reason"),
				human(c.Cluster.now.Sub(parseTime(e.str("lastTimestamp")))), e.str("source", "component"), e.str("message")))
		}
	}
	if len(rows) == 0 {
		fmt.Fprintln(c.out, "Events:  <none>")
		return
	}
	w := newTable(c.out)
	fmt.Fprintf(w, "Events:\n  Type\tReason\tAge\tFrom\tMessage\n  ----\t------\t----\t----\t-------\n%s\n", strings.Join(rows, "\n"))
	_ = w.Flush()
}
