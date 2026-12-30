package course

import (
	"errors"
	"fmt"
	"slices"
	"strings"
	"time"
	"unicode"

	"github.com/tatar-ncf/tatarnetes/freeze"

	"github.com/tatar-ncf/tatarnetes/lab/cluster"
)

const (
	ordinaryDay = "2026-06-19" // the Friday before
	sabantuy    = "2026-06-20" // a verified date of data/holidays.tt
	deployments = "deployments"
	cyrillic    = "cyrl" // the values of AYDA_ALIF
	latin       = "latin"
	arabic      = "arab"
	raceLimit   = 30 * time.Second
)

// Exercises are the labs in the order the page lists them.
var Exercises = []*Exercise{
	{
		ID: "scripts", Title: "Three scripts", Day: ordinaryDay,
		Goal: "Tatar has been written in Arabic, Latin and Cyrillic letters, and ayda reads and answers in all three. " +
			"List the pods of the namespace `bazaar` once in each script, with ayda answering in the script you typed.",
		Steps: []string{
			"Start in Cyrillic: `ayda күрсәт кузаклар -n bazaar`. The line with the elephant shows the kubectl command behind it.",
			"Switch to Latin with `export AYDA_ALIF=latin`. Type `ayda kür` and press Tab, then `kuz` and Tab again: the two words that fit appear below the line, and the plural is the one with `-lar`. Finish with `-n bazaar`.",
			"Switch to Arabic with `export AYDA_ALIF=arab`. The dictionary, `ayda сүзлек`, now prints in Arabic script, and its first example at the bottom is the command you need. Copy it and add `-n bazaar`.",
		},
		env:   map[string]string{"AYDA_LANG": "tt"},
		setup: func(l *Lab) error { return l.bazaar("web", "api") },
		check: checkScripts,
	},
	{
		ID: "explain", Title: "Read the error", Day: ordinaryDay, File: "web.yaml",
		Goal: "`web.yaml` should give the namespace `bazaar` three replicas of `web`, but the cluster refuses it. " +
			"Find the mistake with аңлат, the Tatar kubectl explain, and get three pods ready.",
		Steps: []string{
			"Apply the manifest: `ayda кулла -f web.yaml -n bazaar`. The API server names a field it does not know.",
			"Ask what a deployment's spec does have: `ayda аңлат урнаштыру.spec`. The first lines are the project's glossary, the rest is the schema.",
			"Correct the field in the editor and apply the file again.",
			"Watch the pods with `ayda күрсәт кузаклар -n bazaar` until all three are ready.",
		},
		setup: func(l *Lab) error {
			l.Write("web.yaml", brokenManifest)
			return l.do("", "create", "namespace", "bazaar")
		},
		check: checkExplain,
	},
	{
		ID: "breakglass", Title: "An emergency on Sabantuy", Day: sabantuy,
		Goal: "It is Sabantuy, and changes in the namespace `shop` are frozen. Payments are down, and `web` needs five replicas now. " +
			"Get them running and leave the freeze in place.",
		Steps: []string{
			"Try it: `ayda күпәйт урнаштыру web --replicas=5 -n shop`. Read the refusal to the end: it says what an emergency needs.",
			"Annotate the deployment with the reason: `ayda annotate урнаштыру web tatar-ncf.github.io/break-glass=\"INC-42: payments down\" -n shop`.",
			"Scale again. The change goes through with a warning that repeats your reason.",
		},
		setup: func(l *Lab) error { return l.shop() },
		check: checkBreakGlass,
	},
	{
		ID: "warn", Title: "Warn, do not refuse", Day: sabantuy,
		Goal: "The team of the namespace `bazaar` wants to hear about the holiday but keep working. " +
			"Opt `bazaar` in so that a change there goes through with a warning, while `shop` stays frozen.",
		Steps: []string{
			"See how `shop` does it: `ayda күрсәт мәйданнар --show-labels`.",
			"Give `bazaar` the same label with the value `warn`: `ayda label мәйдан bazaar tatar-ncf.github.io/change-freeze=warn`.",
			"Change something in `bazaar`, for example scale `web`, and look for the warning.",
		},
		setup: func(l *Lab) error { return errors.Join(l.shop(), l.bazaar("web")) },
		check: checkWarn,
	},
	{
		ID: "race", Title: "The race of deployments", Day: sabantuy, File: "menu.yaml",
		Goal: "At Sabantuy horses race; here deployments do, and the clock shows where a rollout loses its time. " +
			"Find out why `menu` comes last in `bazaar`, and get all three deployments to the finish within 30 seconds.",
		Steps: []string{
			"Start the race: `ayda сабантуй web api menu -n bazaar --yes`. It restarts the three deployments and times them.",
			"Compare the columns of the result: waiting for a turn, scheduling, starting, or the readiness probe. One of them holds `menu` back.",
			"Find the setting in `menu.yaml`, lower it, and apply the file with `ayda кулла -f menu.yaml -n bazaar`. Keep the probe itself: without it, traffic reaches pods that are not ready.",
			"Race again.",
		},
		setup: func(l *Lab) error {
			menu := manifest("menu", 2, 30)
			l.Write("menu.yaml", menu)
			return errors.Join(
				l.do("", "create", "namespace", "bazaar"),
				l.do(manifest("web", 2, 1), "apply", "-f", "-", "-n", "bazaar"),
				l.do(manifest("api", 3, 3), "apply", "-f", "-", "-n", "bazaar"),
				l.do(menu, "apply", "-f", "-", "-n", "bazaar"),
				l.settle("bazaar", "web", "api", "menu"),
			)
		},
		check: checkRace,
	},
}

func manifest(name string, replicas, delay int) string {
	return fmt.Sprintf(`apiVersion: apps/v1
kind: Deployment
metadata:
  name: %[1]s
spec:
  replicas: %[2]d
  selector:
    matchLabels:
      app: %[1]s
  template:
    metadata:
      labels:
        app: %[1]s
    spec:
      containers:
      - name: %[1]s
        image: registry.k8s.io/e2e-test-images/agnhost:2.53
        args: [netexec, --http-port=8080]
        ports:
        - containerPort: 8080
        readinessProbe:
          httpGet:
            path: /healthz
            port: 8080
          initialDelaySeconds: %[3]d
`, name, replicas, delay)
}

var brokenManifest = strings.Replace(manifest("web", 3, 2), "replicas:", "replica:", 1)

// bazaar is a namespace outside of the freeze with some deployments.
func (l *Lab) bazaar(names ...string) error {
	errs := []error{l.do("", "create", "namespace", "bazaar")}
	for _, n := range names {
		errs = append(errs, l.do(manifest(n, 2, 1), "apply", "-f", "-", "-n", "bazaar"))
	}
	return errors.Join(append(errs, l.settle("bazaar", names...))...)
}

// shop is a namespace the freeze guards; web was there before the holiday.
func (l *Lab) shop() error {
	return errors.Join(
		l.do("", "create", "namespace", "shop"),
		l.do(manifest("web", 2, 1), "apply", "-f", "-", "-n", "shop"),
		l.settle("shop", "web"),
		l.do("", "label", "namespace", "shop", freeze.NamespaceLabel+"="+freeze.ModeEnforce),
	)
}

func (l *Lab) settle(ns string, names ...string) error {
	for range 300 {
		if l.settled(ns, names...) {
			return nil
		}
		l.Cluster.Advance(time.Second)
	}
	return fmt.Errorf("%v in %s did not settle", names, ns)
}

func (l *Lab) settled(ns string, names ...string) bool {
	return !slices.ContainsFunc(names, func(n string) bool { return !l.Cluster.Settled(ns, n) })
}

// writtenIn tells the script of a word.
func writtenIn(word string) string {
	for _, r := range word {
		switch {
		case unicode.Is(unicode.Arabic, r):
			return arabic
		case unicode.Is(unicode.Cyrillic, r):
			return cyrillic
		}
	}
	return latin
}

// kubectlWords are Latin letters too, but not Tatar.
var kubectlWords = []string{"get", "pods", "pod", "po"}

func checkScripts(l *Lab) error {
	names := map[string]string{cyrillic: "Cyrillic", latin: "Latin", arabic: "Arabic"}
	var missing []string
	for _, script := range []string{cyrillic, latin, arabic} {
		done := slices.ContainsFunc(l.runs, func(r run) bool {
			return r.exit == 0 && r.env["AYDA_ALIF"] == script && r.env["AYDA_LANG"] == "tt" && len(r.args) > 1 &&
				writtenIn(r.args[0]) == script && writtenIn(r.args[1]) == script &&
				!slices.Contains(kubectlWords, r.args[0]) && !slices.Contains(kubectlWords, r.args[1]) &&
				slices.Contains(r.reads, read{"pods", "bazaar"})
		})
		if !done {
			missing = append(missing, names[script])
		}
	}
	if len(missing) > 0 {
		return fmt.Errorf("no list of the pods of bazaar yet with both the command and the answer in: %s", strings.Join(missing, ", "))
	}
	return nil
}

func checkExplain(l *Lab) error {
	d := l.Cluster.Get(deployments, "bazaar", "web")
	if d == nil {
		return errors.New("there is no deployment web in bazaar yet")
	}
	want, ready := replicas(d)
	if !strings.Contains(d.Annotation("kubectl.kubernetes.io/last-applied-configuration"), `"replicas":3`) {
		return errors.New("the manifest that web came from does not ask for three replicas")
	}
	if want != 3 || ready != 3 || !l.settled("bazaar", "web") {
		return fmt.Errorf("web has %d of 3 replicas ready", ready)
	}
	return nil
}

func replicas(d cluster.Object) (want, ready int) {
	return d.Number("spec", "replicas"), d.Number("status", "readyReplicas")
}

func (l *Lab) mode(ns string) string {
	o := l.Cluster.Get("namespaces", "", ns)
	return o.Label(freeze.NamespaceLabel)
}

func checkBreakGlass(l *Lab) error {
	if l.mode("shop") != freeze.ModeEnforce {
		return errors.New("the namespace shop is no longer frozen: the freeze must stay in place")
	}
	d := l.Cluster.Get(deployments, "shop", "web")
	if d == nil {
		return errors.New("the deployment web is gone")
	}
	if strings.TrimSpace(d.Annotation(freeze.BreakGlassAnnotation)) == "" {
		return errors.New("web does not say why it had to change: the break-glass annotation is missing")
	}
	if want, ready := replicas(d); want != 5 || ready != 5 {
		return fmt.Errorf("web has %d ready replicas and asks for %d, not 5", ready, want)
	}
	return nil
}

func checkWarn(l *Lab) error {
	if l.mode("shop") != freeze.ModeEnforce {
		return errors.New("the namespace shop is no longer frozen")
	}
	if m := l.mode("bazaar"); m != freeze.ModeWarn {
		return fmt.Errorf("the namespace bazaar has the label %s=%q, not \"warn\"", freeze.NamespaceLabel, m)
	}
	warned := slices.ContainsFunc(l.Cluster.Changes, func(c cluster.Change) bool {
		return c.Namespace == "bazaar" && c.Allowed && len(c.Warnings) > 0
	})
	if !warned {
		return errors.New("no change in bazaar has met the warning yet")
	}
	return nil
}

func checkRace(l *Lab) error {
	menu := l.Cluster.Get(deployments, "bazaar", "menu")
	if menu == nil {
		return errors.New("the deployment menu is gone")
	}
	if menu.ProbePath() != "/healthz" {
		return errors.New("menu has lost its readiness probe")
	}
	if !slices.ContainsFunc(l.runs, func(r run) bool { return r.exit == 0 && raced(r) }) {
		return errors.New("the three deployments have not raced to the finish yet")
	}
	slowest := time.Duration(0)
	for _, n := range []string{"web", "api", "menu"} {
		took, raced := l.Cluster.LastRollout("bazaar", n)
		if !raced {
			return fmt.Errorf("the last rollout of %s was not a race: start it again with all three", n)
		}
		slowest = max(slowest, took)
	}
	if slowest > raceLimit {
		return fmt.Errorf("the slowest deployment took %.0f seconds, more than %.0f", slowest.Seconds(), raceLimit.Seconds())
	}
	return nil
}

// raced reports whether a command was a race that restarted deployments.
func raced(r run) bool {
	return len(r.args) > 0 && slices.Contains(raceVerbs, r.args[0]) && !slices.Contains(r.args, "--last") && !slices.Contains(r.args, "--соңгы")
}

var raceVerbs = []string{"сабантуй", "sabantuy", "race"}
