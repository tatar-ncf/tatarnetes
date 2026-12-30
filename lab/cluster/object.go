package cluster

import (
	"encoding/json"
	"fmt"
	"maps"
	"slices"
	"strconv"
	"strings"
	"time"

	"sigs.k8s.io/yaml"
)

// Object is an API object as JSON has it.
type Object map[string]any

const (
	apps          = "apps"
	kDeployments  = "deployments"
	kReplicaSets  = "replicasets"
	kPods         = "pods"
	kServices     = "services"
	kConfigMaps   = "configmaps"
	kNamespaces   = "namespaces"
	kNodes        = "nodes"
	kEvents       = "events"
	statusTrue    = "True"
	statusFalse   = "False"
	hashLabel     = "pod-template-hash"
	revisionKey   = "deployment.kubernetes.io/revision"
	historyKey    = "deployment.kubernetes.io/revision-history"
	restartedKey  = "kubectl.kubernetes.io/restartedAt"
	lastAppliedKV = "kubectl.kubernetes.io/last-applied-configuration"
)

// The fields of the objects this package reads and writes most.
const (
	fAPIVersion    = "apiVersion"
	fKind          = "kind"
	fMetadata      = "metadata"
	fName          = "name"
	fNamespace     = "namespace"
	fLabels        = "labels"
	fAnnotations   = "annotations"
	fSpec          = "spec"
	fReplicas      = "replicas"
	fTemplate      = "template"
	fImage         = "image"
	fStatus        = "status"
	fReadyReplicas = "readyReplicas"
	fType          = "type"
	fTurned        = "lastTransitionTime"
	condReady      = "Ready"
	phasePending   = "Pending"
	none           = "<none>"
)

// get walks nested maps; nil when a step is missing.
func (o Object) get(path ...string) any {
	var v any = map[string]any(o)
	for _, k := range path {
		m, ok := v.(map[string]any)
		if !ok {
			return nil
		}
		v = m[k]
	}
	return v
}

func (o Object) str(path ...string) string {
	s, _ := o.get(path...).(string)
	return s
}

func (o Object) num(path ...string) int {
	switch n := o.get(path...).(type) {
	case int64:
		return int(n)
	case int:
		return n
	case float64:
		return int(n)
	}
	return 0
}

func (o Object) list(path ...string) []any {
	l, _ := o.get(path...).([]any)
	return l
}

// set writes a value, creating the maps on the way.
func (o Object) set(value any, path ...string) {
	m := map[string]any(o)
	for _, k := range path[:len(path)-1] {
		next, ok := m[k].(map[string]any)
		if !ok {
			next = map[string]any{}
			m[k] = next
		}
		m = next
	}
	m[path[len(path)-1]] = value
}

func (o Object) del(path ...string) {
	if m, ok := o.get(path[:len(path)-1]...).(map[string]any); ok {
		delete(m, path[len(path)-1])
	}
}

func (o Object) name() string       { return o.str(fMetadata, fName) }
func (o Object) namespace() string  { return o.str(fMetadata, fNamespace) }
func (o Object) uid() string        { return o.str(fMetadata, "uid") }
func (o Object) created() time.Time { return parseTime(o.str(fMetadata, "creationTimestamp")) }

func (o Object) labels() map[string]string      { return stringMap(o.get(fMetadata, fLabels)) }
func (o Object) annotations() map[string]string { return stringMap(o.get(fMetadata, fAnnotations)) }

// Annotation is the value of one annotation.
func (o Object) Annotation(key string) string { return o.annotations()[key] }

// Label is the value of one label.
func (o Object) Label(key string) string { return o.labels()[key] }

// Number is a whole number at a path, 0 when there is none.
func (o Object) Number(path ...string) int { return o.num(path...) }

func stringMap(v any) map[string]string {
	m, _ := v.(map[string]any)
	out := make(map[string]string, len(m))
	for k, v := range m {
		out[k] = fmt.Sprint(v)
	}
	return out
}

func anyMap(m map[string]string) map[string]any {
	out := make(map[string]any, len(m))
	for k, v := range m {
		out[k] = v
	}
	return out
}

func clone[T any](v T) T {
	switch x := any(v).(type) {
	case Object:
		c, _ := any(Object(clone(map[string]any(x)))).(T)
		return c
	case map[string]any:
		out := make(map[string]any, len(x))
		for k, e := range x {
			out[k] = clone(e)
		}
		c, _ := any(out).(T)
		return c
	case []any:
		out := make([]any, len(x))
		for i, e := range x {
			out[i] = clone(e)
		}
		c, _ := any(out).(T)
		return c
	}
	return v
}

// decode reads one YAML or JSON document.
func decode(doc []byte) (Object, error) {
	j, err := yaml.YAMLToJSONStrict(doc)
	if err != nil {
		return nil, err //nolint:wrapcheck // the caller names the file
	}
	return fromJSON(j)
}

func fromJSON(j []byte) (Object, error) {
	d := json.NewDecoder(strings.NewReader(string(j)))
	d.UseNumber()
	var o map[string]any
	if err := d.Decode(&o); err != nil {
		return nil, fmt.Errorf("not an object: %w", err)
	}
	numbers(o)
	return o, nil
}

// numbers turns json.Number into int64 or float64, in place.
func numbers(v any) any {
	switch x := v.(type) {
	case json.Number:
		if n, err := x.Int64(); err == nil {
			return n
		}
		f, _ := x.Float64()
		return f
	case map[string]any:
		for k, e := range x {
			x[k] = numbers(e)
		}
	case []any:
		for i, e := range x {
			x[i] = numbers(e)
		}
	}
	return v
}

func (o Object) json() []byte {
	b, err := json.Marshal(o)
	if err != nil {
		return []byte("{}") // the object came from JSON
	}
	return b
}

func stamp(t time.Time) string { return t.UTC().Format(time.RFC3339) }

func parseTime(s string) time.Time {
	t, _ := time.Parse(time.RFC3339, s)
	return t
}

// selector is a parsed label selector.
type selector []requirement

type requirement struct {
	key    string
	values []string // empty: the key is enough
	negate bool
}

func parseSelector(s string) (selector, error) {
	var out selector
	for s = strings.TrimSpace(s); s != ""; {
		part, rest := s, ""
		if i := topComma(s); i >= 0 {
			part, rest = s[:i], s[i+1:]
		}
		r, err := parseRequirement(strings.TrimSpace(part))
		if err != nil {
			return nil, err
		}
		out = append(out, r)
		s = strings.TrimSpace(rest)
	}
	return out, nil
}

// topComma is the first comma outside of parentheses.
func topComma(s string) int {
	depth := 0
	for i, r := range s {
		switch r {
		case '(':
			depth++
		case ')':
			depth--
		case ',':
			if depth == 0 {
				return i
			}
		}
	}
	return -1
}

func parseRequirement(p string) (requirement, error) {
	if head, set, ok := strings.Cut(p, "("); ok {
		f := strings.Fields(head)
		if len(f) < 2 || !strings.HasSuffix(set, ")") {
			return requirement{}, fmt.Errorf("unable to parse requirement: %s", p)
		}
		values := strings.Split(strings.TrimSuffix(set, ")"), ",")
		for i := range values {
			values[i] = strings.TrimSpace(values[i])
		}
		return requirement{key: f[0], values: values, negate: f[1] == "notin"}, nil
	}
	if k, v, ok := strings.Cut(p, "!="); ok {
		return requirement{key: k, values: []string{v}, negate: true}, nil
	}
	if k, v, ok := strings.Cut(p, "="); ok {
		return requirement{key: strings.TrimSpace(k), values: []string{strings.TrimPrefix(strings.TrimSpace(v), "=")}}, nil
	}
	return requirement{key: strings.TrimPrefix(p, "!"), negate: strings.HasPrefix(p, "!")}, nil
}

func (s selector) matches(labels map[string]string) bool {
	for _, r := range s {
		v, ok := labels[r.key]
		if ok && len(r.values) > 0 {
			ok = slices.Contains(r.values, v)
		}
		if ok == r.negate {
			return false
		}
	}
	return true
}

func covers(want, have map[string]string) bool {
	for k, v := range want {
		if have[k] != v {
			return false
		}
	}
	return true
}

func sortedKeys[V any](m map[string]V) []string { return slices.Sorted(maps.Keys(m)) }

func joinPairs(m map[string]string, sep string) string {
	if len(m) == 0 {
		return none
	}
	var out []string
	for _, k := range sortedKeys(m) {
		out = append(out, k+"="+m[k])
	}
	return strings.Join(out, sep)
}

func atoi(s string) int {
	n, _ := strconv.Atoi(s)
	return n
}
