// Package cluster is the simulated Kubernetes cluster of the browser labs: a
// store of API objects, a clock that moves only when somebody waits, the
// deployment and replica set controllers, a node that pulls, starts and probes
// containers in whole seconds, and a kubectl that speaks to all of it.
//
// What decides about changes is not simulated: every change goes as an
// AdmissionReview to the handler of the project's own package freeze, picked by
// the namespace label the way the chart's webhook configuration does it.
package cluster

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"hash/fnv"
	"math/rand/v2"
	"net/http"
	"slices"
	"strconv"
	"strings"
	"time"

	"github.com/tatar-ncf/tatarnetes/freeze"
)

// The users of the cluster.
const (
	User          = "alsu"
	controllers   = "system:kube-controller-manager"
	rsController  = "system:serviceaccount:kube-system:replicaset-controller"
	defaultSpace  = "default"
	alphabet      = "bcdfghjklmnpqrstvwxz2456789"
	webhookSuffix = ".change-freeze.tatar-ncf.github.io"
)

// Kind is one resource type the cluster stores.
type Kind struct {
	Plural, Kind, Group string
	Short               []string
	Namespaced          bool
}

var kinds = []Kind{
	{kPods, "Pod", "", []string{"po", "pod"}, true},
	{kDeployments, "Deployment", apps, []string{"deploy", "deployment"}, true},
	{kReplicaSets, "ReplicaSet", apps, []string{"rs", "replicaset"}, true},
	{kServices, "Service", "", []string{"svc", "service"}, true},
	{kConfigMaps, "ConfigMap", "", []string{"cm", "configmap"}, true},
	{kEvents, "Event", "", []string{"ev", "event"}, true},
	{kNamespaces, "Namespace", "", []string{"ns", fNamespace}, false},
	{kNodes, "Node", "", []string{"no", "node"}, false},
}

func (k Kind) apiVersion() string {
	if k.Group == "" {
		return "v1"
	}
	return k.Group + "/v1"
}

// qualified is "deployments.apps", the way errors name a resource.
func (k Kind) qualified() string { return strings.TrimSuffix(k.Plural+"."+k.Group, ".") }

// ref is "deployment.apps", the way kubectl names what it changed.
func (k Kind) ref() string { return strings.TrimSuffix(strings.ToLower(k.Kind)+"."+k.Group, ".") }

func findKind(name string) (Kind, bool) {
	name = strings.ToLower(name)
	for _, k := range kinds {
		if name == k.Plural || slices.Contains(k.Short, name) || name == k.qualified() || name == k.ref() {
			return k, true
		}
	}
	return Kind{}, false
}

// Change is one request to change the cluster, for the checks of the labs.
type Change struct {
	Time      time.Time
	User      string
	Operation string // CREATE, UPDATE or DELETE
	Resource  string // deployments, deployments/scale, ...
	Namespace string
	Name      string
	Allowed   bool
	Message   string // the refusal
	Warnings  []string
}

// Cluster holds the objects. It is not safe for concurrent use; Kubectl locks it.
type Cluster struct {
	// Changes are the requests of the user, oldest first.
	Changes []Change

	now     time.Time
	objects map[string]map[string]Object // plural -> namespace/name -> object
	plans   map[string]*plan             // pod uid -> what the node will do and when
	pulled  map[string]bool              // images on the node
	freeze  http.Handler
	rng     *rand.Rand
	serial  int
}

// New returns a cluster with one node and the usual namespaces. The clock
// starts at now; webhook answers at /validate/<mode>.
func New(now time.Time) *Cluster {
	c := &Cluster{
		now: now.Truncate(time.Second), objects: map[string]map[string]Object{}, plans: map[string]*plan{},
		pulled: map[string]bool{}, rng: rand.New(rand.NewPCG(1427, 1886)), //nolint:gosec // names of pods, not secrets
	}
	for _, k := range kinds {
		c.objects[k.Plural] = map[string]Object{}
	}
	c.now = c.now.Add(-26 * time.Hour)
	for _, ns := range []string{defaultSpace, "kube-system"} {
		c.put(kNamespaces, Object{fMetadata: map[string]any{fName: ns}})
	}
	c.put(kNodes, Object{
		fMetadata: map[string]any{fName: "tatar-1", fLabels: map[string]any{"kubernetes.io/hostname": "tatar-1"}},
		fStatus: map[string]any{
			"conditions": []any{map[string]any{fType: condReady, fStatus: statusTrue}},
			"nodeInfo":   map[string]any{"kubeletVersion": "v1.38.0"},
		},
	})
	c.now = c.now.Add(26 * time.Hour)
	return c
}

// UseFreeze puts the change freeze in front of the cluster. Its clock and its
// view of parent objects become the cluster's.
func (c *Cluster) UseFreeze(f *freeze.Freeze) {
	f.Now = c.Now
	f.Parents = parents{c}
	c.freeze = f
}

// Now is the cluster's clock.
func (c *Cluster) Now() time.Time { return c.now }

// parents answers the question the webhook asks the API server for a scale.
type parents struct{ c *Cluster }

func (p parents) Annotations(_ context.Context, r *freeze.Request) (map[string]string, error) {
	o := p.c.Get(r.Resource.Resource, r.Namespace, r.Name)
	if o == nil {
		return nil, fmt.Errorf("%s %q not found", r.Resource.Resource, r.Name)
	}
	return o.annotations(), nil
}

// Get returns an object, or nil. Do not change it.
func (c *Cluster) Get(plural, namespace, name string) Object {
	if k, ok := findKind(plural); ok && !k.Namespaced {
		namespace = ""
	}
	return c.objects[plural][namespace+"/"+name]
}

// List returns the objects of a namespace ("" for all), sorted.
func (c *Cluster) List(plural, namespace string) []Object {
	var out []Object
	for _, key := range sortedKeys(c.objects[plural]) {
		if ns, _, _ := strings.Cut(key, "/"); namespace == "" || ns == namespace {
			out = append(out, c.objects[plural][key])
		}
	}
	return out
}

// put stores an object past admission, filling in what the API server fills in.
func (c *Cluster) put(plural string, o Object) Object {
	k, _ := findKind(plural)
	o[fAPIVersion], o[fKind] = k.apiVersion(), k.Kind
	if o.uid() == "" {
		c.serial++
		o.set(fmt.Sprintf("%08x-7a7a-4a7a-8a7a-%012x", c.rng.Uint32(), c.serial), fMetadata, "uid")
		o.set(stamp(c.now), fMetadata, "creationTimestamp")
		if plural == kDeployments || plural == kReplicaSets {
			o.set(int64(1), fMetadata, "generation")
		}
	}
	if plural == kNamespaces {
		o.set(o.name(), fMetadata, fLabels, "kubernetes.io/metadata.name")
		o.set("Active", fStatus, "phase")
	}
	c.serial++
	o.set(strconv.Itoa(1000+c.serial), fMetadata, "resourceVersion")
	c.objects[plural][o.namespace()+"/"+o.name()] = o
	return o
}

func (c *Cluster) remove(plural string, o Object) {
	delete(c.objects[plural], o.namespace()+"/"+o.name())
	delete(c.plans, o.uid())
}

// request is a change on its way through admission.
type request struct {
	user, op, plural, sub string
	namespace, name       string
	old, new              Object
}

// admit asks the freeze about a change and records it. The returned error is
// the API server's refusal.
func (c *Cluster) admit(r request) (warnings []string, err error) {
	ch := Change{
		Time: c.now, User: r.user, Operation: r.op, Resource: strings.TrimSuffix(r.plural+"/"+r.sub, "/"),
		Namespace: r.namespace, Name: r.name, Allowed: true,
	}
	mode := ""
	if r.namespace != "" && c.freeze != nil {
		mode = c.Get(kNamespaces, "", r.namespace).labels()[freeze.NamespaceLabel]
	}
	if mode == freeze.ModeEnforce || mode == freeze.ModeWarn {
		resp, rerr := c.review(r, mode)
		if rerr != nil {
			return nil, rerr
		}
		ch.Allowed, ch.Warnings = resp.Allowed, resp.Warnings
		if !resp.Allowed {
			ch.Message = resp.Result.Message
			err = &apiError{"Forbidden", fmt.Sprintf("admission webhook %q denied the request: %s", mode+webhookSuffix, ch.Message)}
		}
	}
	if r.user == User {
		c.Changes = append(c.Changes, ch)
	}
	return ch.Warnings, err
}

// review sends an AdmissionReview the way the API server does, as JSON.
func (c *Cluster) review(r request, mode string) (*freeze.Response, error) {
	k, _ := findKind(r.plural)
	req := &freeze.Request{
		UID: strconv.Itoa(c.serial), SubResource: r.sub, Namespace: r.namespace, Name: r.name, Operation: r.op,
		UserInfo: freeze.UserInfo{Username: r.user, Groups: []string{"system:authenticated"}},
	}
	req.Kind.Group, req.Kind.Version, req.Kind.Kind = k.Group, "v1", k.Kind
	req.Resource.Group, req.Resource.Version, req.Resource.Resource = k.Group, "v1", k.Plural
	if r.new != nil {
		req.Object = r.new.json()
	}
	if r.old != nil {
		req.OldObject = r.old.json()
	}
	body, err := json.Marshal(freeze.Review{APIVersion: "admission.k8s.io/v1", Kind: "AdmissionReview", Request: req})
	if err != nil {
		return nil, fmt.Errorf("admission review: %w", err)
	}
	hr, err := http.NewRequestWithContext(context.Background(), http.MethodPost, "https://freeze/validate/"+mode, bytes.NewReader(body))
	if err != nil {
		return nil, fmt.Errorf("admission review: %w", err)
	}
	w := &answer{header: http.Header{}, code: http.StatusOK}
	c.freeze.ServeHTTP(w, hr)
	var out freeze.Review
	if err := json.Unmarshal(w.body.Bytes(), &out); err != nil || out.Response == nil {
		return nil, fmt.Errorf("the webhook answered %d: %s", w.code, w.body.String())
	}
	return out.Response, nil
}

// answer is the ResponseWriter the webhook writes to.
type answer struct {
	header http.Header
	code   int
	body   bytes.Buffer
}

func (a *answer) Header() http.Header         { return a.header }
func (a *answer) WriteHeader(code int)        { a.code = code }
func (a *answer) Write(p []byte) (int, error) { return a.body.Write(p) } //nolint:wrapcheck // a buffer takes everything

// apiError is an error of the API server; kubectl prints its reason.
type apiError struct{ reason, message string }

func (e *apiError) Error() string { return e.message }

func notFound(k Kind, name string) error {
	return &apiError{"NotFound", fmt.Sprintf("%s %q not found", k.qualified(), name)}
}

func (c *Cluster) event(involved Object, reason, component, message string) {
	k, _ := findKind(involved.str(fKind))
	c.serial++
	c.put(kEvents, Object{
		fMetadata: map[string]any{fName: fmt.Sprintf("%s.%016x", involved.name(), c.serial), fNamespace: involved.namespace()},
		"involvedObject": map[string]any{
			fAPIVersion: k.apiVersion(), fKind: k.Kind, fName: involved.name(), fNamespace: involved.namespace(), "uid": involved.uid(),
		},
		fType: "Normal", "reason": reason, "message": message, "count": int64(1),
		"firstTimestamp": stamp(c.now), "lastTimestamp": stamp(c.now), "source": map[string]any{"component": component},
	})
}

func (c *Cluster) suffix() string {
	b := make([]byte, 5)
	for i := range b {
		b[i] = alphabet[c.rng.IntN(len(alphabet))]
	}
	return string(b)
}

func templateHash(template any) string {
	h := fnv.New64a()
	b, _ := json.Marshal(template) // maps marshal with sorted keys
	_, _ = h.Write(b)
	n := h.Sum64()
	out := make([]byte, 10)
	for i := range out {
		out[i] = alphabet[n%uint64(len(alphabet))]
		n /= uint64(len(alphabet))
	}
	return string(out)
}
