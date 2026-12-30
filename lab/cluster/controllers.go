package cluster

import (
	"fmt"
	"sort"
	"strconv"
	"strings"
	"time"
)

// How long the node takes, in seconds.
const (
	scheduleTime = 1
	pullTime     = 3 // the first time an image is used
	startTime    = 1
)

// plan is what the node does with a pod.
type plan struct{ scheduled, started, ready time.Time }

// Advance moves the clock, second by second, and lets the controllers and the
// node act on each of them.
func (c *Cluster) Advance(d time.Duration) {
	end := c.now.Add(d)
	for {
		next := c.now.Truncate(time.Second).Add(time.Second)
		if next.After(end) {
			c.now = end
			return
		}
		c.now = next
		c.runNode()
		c.reconcile()
	}
}

// reconcile runs the controllers once.
func (c *Cluster) reconcile() {
	for _, d := range c.List(kDeployments, "") {
		c.reconcileDeployment(d)
	}
	for _, rs := range c.List(kReplicaSets, "") {
		c.reconcileReplicaSet(rs)
	}
	for _, d := range c.List(kDeployments, "") {
		c.deploymentStatus(d)
	}
}

func (c *Cluster) reconcileDeployment(d Object) {
	d.set(int64(d.num(fMetadata, "generation")), fStatus, "observedGeneration")
	current, old := c.replicaSets(d)
	if current == nil {
		current = c.newReplicaSet(d)
	}
	c.adoptRevision(d, current, old)
	want := d.num(fSpec, fReplicas)
	surge, unavailable := (want+3)/4, want/4

	oldTotal, oldReady := 0, 0
	for _, rs := range old {
		oldTotal += rs.num(fSpec, fReplicas)
		oldReady += rs.num(fStatus, fReadyReplicas)
	}
	if oldTotal == 0 {
		c.scaleReplicaSet(d, current, want)
		return
	}
	if size := min(want, want+surge-oldTotal); size > current.num(fSpec, fReplicas) {
		c.scaleReplicaSet(d, current, size)
	}
	spare := oldReady + current.num(fStatus, fReadyReplicas) - (want - unavailable)
	for _, rs := range old {
		size := rs.num(fSpec, fReplicas)
		// Pods that never became ready give no availability to lose.
		drop := min(size, max(0, spare)+size-min(size, rs.num(fStatus, fReadyReplicas)))
		if drop > 0 {
			c.scaleReplicaSet(d, rs, size-drop)
			spare -= drop
		}
	}
}

// replicaSets splits a deployment's replica sets into the one of the present
// template and the others, oldest first.
func (c *Cluster) replicaSets(d Object) (current Object, old []Object) {
	hash := templateHash(d.get(fSpec, fTemplate))
	for _, rs := range c.List(kReplicaSets, d.namespace()) {
		if owner(rs) != d.uid() {
			continue
		}
		if rs.labels()[hashLabel] == hash {
			current = rs
		} else {
			old = append(old, rs)
		}
	}
	sort.SliceStable(old, func(i, j int) bool { return old[i].created().Before(old[j].created()) })
	return current, old
}

func owner(o Object) string {
	refs := o.list(fMetadata, "ownerReferences")
	if len(refs) == 0 {
		return ""
	}
	ref, _ := refs[0].(map[string]any)
	return Object(ref).str("uid")
}

func ownerRef(o Object) []any {
	return []any{map[string]any{
		fAPIVersion: o.str(fAPIVersion), fKind: o.str(fKind), fName: o.name(), "uid": o.uid(),
		"controller": true, "blockOwnerDeletion": true,
	}}
}

func (c *Cluster) newReplicaSet(d Object) Object {
	hash := templateHash(d.get(fSpec, fTemplate))
	template := Object{}
	if t, ok := clone(d.get(fSpec, fTemplate)).(map[string]any); ok {
		template = t
	}
	template.set(hash, fMetadata, fLabels, hashLabel)
	match := stringMap(d.get(fSpec, "selector", "matchLabels"))
	match[hashLabel] = hash
	return c.put(kReplicaSets, Object{
		fMetadata: map[string]any{
			fName: d.name() + "-" + hash, fNamespace: d.namespace(),
			fLabels: anyMap(stringMap(template.get(fMetadata, fLabels))), "ownerReferences": ownerRef(d),
			fAnnotations: map[string]any{},
		},
		fSpec: map[string]any{
			fReplicas: int64(0), "selector": map[string]any{"matchLabels": anyMap(match)}, fTemplate: map[string]any(template),
		},
		fStatus: map[string]any{fReplicas: int64(0), fReadyReplicas: int64(0)},
	})
}

// adoptRevision numbers the current replica set after all others; one that a
// rollback brings back keeps the number it had in its history.
func (c *Cluster) adoptRevision(d, current Object, old []Object) {
	top := 0
	for _, rs := range old {
		top = max(top, atoi(rs.Annotation(revisionKey)))
	}
	have := atoi(current.Annotation(revisionKey))
	if have <= top {
		if have > 0 {
			history := strings.TrimPrefix(current.Annotation(historyKey)+","+strconv.Itoa(have), ",")
			current.set(history, fMetadata, fAnnotations, historyKey)
		}
		current.set(strconv.Itoa(top+1), fMetadata, fAnnotations, revisionKey)
		c.progress(d, "ReplicaSetUpdated", fmt.Sprintf("ReplicaSet %q is progressing.", current.name()))
	}
	d.set(current.Annotation(revisionKey), fMetadata, fAnnotations, revisionKey)
}

func (c *Cluster) scaleReplicaSet(d, rs Object, size int) {
	from := rs.num(fSpec, fReplicas)
	if from == size {
		return
	}
	rs.set(int64(size), fSpec, fReplicas)
	verb := "up"
	if size < from {
		verb = "down"
	}
	c.event(d, "ScalingReplicaSet", "deployment-controller",
		fmt.Sprintf("Scaled %s replica set %s from %d to %d", verb, rs.name(), from, size))
}

func (c *Cluster) podsOf(rs Object) []Object {
	var out []Object
	for _, p := range c.List(kPods, rs.namespace()) {
		if owner(p) == rs.uid() {
			out = append(out, p)
		}
	}
	return out
}

func (c *Cluster) reconcileReplicaSet(rs Object) {
	pods := c.podsOf(rs)
	want := rs.num(fSpec, fReplicas)
	for range want - len(pods) {
		if _, err := c.newPod(rs); err != nil {
			break
		}
	}
	// The youngest and the unready go first.
	sort.SliceStable(pods, func(i, j int) bool {
		if ready(pods[i]) != ready(pods[j]) {
			return ready(pods[j])
		}
		return pods[i].created().After(pods[j].created())
	})
	for i := range max(0, len(pods)-want) {
		c.remove(kPods, pods[i])
	}
	pods = c.podsOf(rs)
	n := 0
	for _, p := range pods {
		if ready(p) {
			n++
		}
	}
	rs.set(int64(len(pods)), fStatus, fReplicas)
	rs.set(int64(n), fStatus, fReadyReplicas)
}

func ready(p Object) bool { return condition(p, condReady).str(fStatus) == statusTrue }

func condition(o Object, kind string) Object {
	for _, v := range o.list(fStatus, "conditions") {
		if m, ok := v.(map[string]any); ok && Object(m).str(fType) == kind {
			return m
		}
	}
	return nil
}

// newPod creates a pod as the replica set controller, through admission.
func (c *Cluster) newPod(rs Object) (Object, error) {
	template := Object{}
	if t, ok := clone(rs.get(fSpec, fTemplate)).(map[string]any); ok {
		template = t
	}
	spec, _ := template[fSpec].(map[string]any)
	pod := Object{
		fAPIVersion: "v1", fKind: "Pod",
		fMetadata: map[string]any{
			fName: rs.name() + "-" + c.suffix(), fNamespace: rs.namespace(),
			fLabels: anyMap(stringMap(template.get(fMetadata, fLabels))), "ownerReferences": ownerRef(rs),
		},
		fSpec: spec,
		fStatus: map[string]any{
			"phase": phasePending,
			"conditions": []any{
				map[string]any{fType: "PodScheduled", fStatus: statusFalse, fTurned: stamp(c.now)},
				map[string]any{fType: condReady, fStatus: statusFalse, fTurned: stamp(c.now)},
			},
			"containerStatuses": []any{},
		},
	}
	if _, err := c.admit(request{user: rsController, op: "CREATE", plural: kPods, namespace: rs.namespace(), name: pod.name(), new: pod}); err != nil {
		return nil, err
	}
	c.put(kPods, pod)
	c.plans[pod.uid()] = c.schedule(pod)
	return pod, nil
}

func (c *Cluster) schedule(pod Object) *plan {
	p := &plan{scheduled: c.now.Add(scheduleTime * time.Second)}
	start, probe := startTime, 0
	for _, ct := range containers(pod) {
		if image := ct.str(fImage); !c.pulled[image] {
			c.pulled[image] = true
			start = startTime + pullTime
		}
		if ct.get("readinessProbe") != nil {
			// The kubelet probes after the initial delay, and success needs a round.
			probe = max(probe, ct.num("readinessProbe", "initialDelaySeconds")+1)
		}
	}
	p.started = p.scheduled.Add(time.Duration(start) * time.Second)
	p.ready = p.started.Add(time.Duration(probe) * time.Second)
	return p
}

func containers(pod Object) []Object {
	var out []Object
	for _, v := range pod.list(fSpec, "containers") {
		if m, ok := v.(map[string]any); ok {
			out = append(out, m)
		}
	}
	return out
}

// runNode moves every pod to the state its plan has for this second.
func (c *Cluster) runNode() {
	for _, pod := range c.List(kPods, "") {
		p := c.plans[pod.uid()]
		if p == nil {
			continue
		}
		if pod.str(fSpec, "nodeName") == "" && !c.now.Before(p.scheduled) {
			pod.set("tatar-1", fSpec, "nodeName")
			c.turn(pod, "PodScheduled")
			c.setContainers(pod, p)
			c.event(pod, "Scheduled", "default-scheduler", fmt.Sprintf("Successfully assigned %s/%s to tatar-1", pod.namespace(), pod.name()))
		}
		if pod.str(fStatus, "phase") == phasePending && !c.now.Before(p.started) {
			pod.set("Running", fStatus, "phase")
			c.serial++
			pod.set(fmt.Sprintf("10.244.0.%d", c.serial%250+4), fStatus, "podIP")
			c.setContainers(pod, p)
			c.event(pod, "Started", "kubelet", "Container started")
		}
		if !ready(pod) && !c.now.Before(p.ready) {
			c.turn(pod, condReady)
			c.setContainers(pod, p)
		}
	}
}

func (c *Cluster) turn(pod Object, kind string) {
	cond := condition(pod, kind)
	cond[fStatus], cond[fTurned] = statusTrue, stamp(c.now)
}

func (c *Cluster) setContainers(pod Object, p *plan) {
	var out []any
	for _, ct := range containers(pod) {
		state := map[string]any{"waiting": map[string]any{"reason": "ContainerCreating"}}
		if !c.now.Before(p.started) {
			state = map[string]any{"running": map[string]any{"startedAt": stamp(p.started)}}
		}
		out = append(out, map[string]any{
			fName: ct.str(fName), fImage: ct.str(fImage), "ready": !c.now.Before(p.ready), "restartCount": int64(0), "state": state,
		})
	}
	pod.set(out, fStatus, "containerStatuses")
}

// progress records a step of a rollout in the deployment's condition.
func (c *Cluster) progress(d Object, reason, message string) {
	cond := condition(d, "Progressing")
	if cond == nil {
		cond = Object{fType: "Progressing", fTurned: stamp(c.now)}
		d.set(append(d.list(fStatus, "conditions"), map[string]any(cond)), fStatus, "conditions")
	}
	cond[fStatus], cond["reason"], cond["message"], cond["lastUpdateTime"] = statusTrue, reason, message, stamp(c.now)
}

func (c *Cluster) deploymentStatus(d Object) {
	current, old := c.replicaSets(d)
	if current == nil {
		return
	}
	total, available := current.num(fStatus, fReplicas), current.num(fStatus, fReadyReplicas)
	oldTotal := 0
	for _, rs := range old {
		oldTotal += rs.num(fStatus, fReplicas)
		available += rs.num(fStatus, fReadyReplicas)
	}
	want := d.num(fSpec, fReplicas)
	for k, v := range map[string]int{
		fReplicas: total + oldTotal, "updatedReplicas": total, fReadyReplicas: available,
		"availableReplicas": available, "unavailableReplicas": max(0, want-available),
	} {
		d.set(int64(v), fStatus, k)
	}
	done := total == want && oldTotal == 0 && current.num(fStatus, fReadyReplicas) == want
	if done && condition(d, "Progressing").str("reason") != "NewReplicaSetAvailable" {
		c.progress(d, "NewReplicaSetAvailable", fmt.Sprintf("ReplicaSet %q has successfully progressed.", current.name()))
	}
}

// Settled reports whether every replica the deployment asks for is ready and
// comes from its present template.
func (c *Cluster) Settled(namespace, name string) bool {
	d := c.Get(kDeployments, namespace, name)
	return d != nil && d.num(fStatus, "observedGeneration") == d.num(fMetadata, "generation") &&
		condition(d, "Progressing").str("reason") == "NewReplicaSetAvailable" && d.num(fStatus, "unavailableReplicas") == 0
}

// ProbePath is the path of the first readiness probe of a deployment's pods.
func (o Object) ProbePath() string {
	template, _ := o.get(fSpec, fTemplate).(map[string]any)
	for _, ct := range containers(template) {
		if p := ct.str("readinessProbe", "httpGet", "path"); p != "" {
			return p
		}
	}
	return ""
}

// LastRollout is how long the present replica set of a deployment took until
// its last pod was ready. ok says that the rollout is finished and that a
// restart, not a new manifest, began it.
func (c *Cluster) LastRollout(namespace, name string) (took time.Duration, ok bool) {
	d := c.Get(kDeployments, namespace, name)
	if d == nil || !c.Settled(namespace, name) {
		return 0, false
	}
	rs, _ := c.replicaSets(d)
	restarted := stringMap(d.get(fSpec, fTemplate, fMetadata, fAnnotations))[restartedKey]
	if rs == nil || restarted != rs.str(fMetadata, "creationTimestamp") {
		return 0, false
	}
	for _, p := range c.podsOf(rs) {
		took = max(took, parseTime(condition(p, condReady).str(fTurned)).Sub(rs.created()))
	}
	return took, true
}
