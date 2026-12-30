package course

import (
	"io/fs"
	"os"
	"path/filepath"
	"slices"
	"strings"
	"testing"

	"sigs.k8s.io/yaml"
)

// repoFiles are the scripts and the data of this repository.
func repoFiles(t *testing.T) Files {
	t.Helper()
	files := Files{}
	for _, dir := range []string{"bin", "lib", "data", "locale", "kullama"} {
		err := filepath.WalkDir(filepath.Join("..", "..", dir), func(p string, d fs.DirEntry, err error) error {
			if err != nil || d.IsDir() {
				return err
			}
			b, err := os.ReadFile(p) //nolint:gosec // the repository's own files
			rel, _ := filepath.Rel(filepath.Join("..", ".."), p)
			files[filepath.ToSlash(rel)] = string(b)
			return err
		})
		if err != nil {
			t.Fatal(err)
		}
	}
	return files
}

const (
	breakGlass = `ayda annotate урнаштыру web tatar-ncf.github.io/break-glass="INC-42: payments down" -n shop`
	scaleShop  = "ayda күпәйт урнаштыру web --replicas=5 -n shop"
	race       = "ayda сабантуй web api menu -n bazaar --yes"
	fixReplica = "sed 's/replica:/replicas:/' web.yaml > fixed.yaml"
	labelWarn  = "ayda label мәйдан bazaar tatar-ncf.github.io/change-freeze=warn"
	scaleWeb   = "ayda күпәйт урнаштыру web --replicas=3 -n bazaar"
)

// answers are ways through the labs: the check must pass for the right ones and
// fail, with the reason, for the others.
var answers = []struct {
	exercise, name string
	commands       []string
	missing        string // part of what the check says; empty: done
}{
	{"scripts", "nothing", nil, "Cyrillic, Latin, Arabic"},
	{"scripts", "kubectl words are not Tatar", []string{"export AYDA_ALIF=latin", "ayda get pods -n bazaar"}, "Latin"},
	{"scripts", "the wrong namespace", []string{"ayda күрсәт кузаклар"}, "Cyrillic, Latin, Arabic"},
	{"scripts", "typed in Latin, answered in Cyrillic", []string{"ayda kürsät kuzaklar -n bazaar"}, "Cyrillic, Latin, Arabic"},
	{"scripts", "two of three", []string{
		"ayda күрсәт кузаклар -n bazaar", "export AYDA_ALIF=latin", "ayda kürsät kuzaklar -n bazaar",
	}, "in: Arabic"},
	{"scripts", "all three", []string{
		"ayda күрсәт кузаклар -n bazaar", "AYDA_ALIF=latin ayda kürsät kuzaklar -n bazaar", "AYDA_ALIF=arab ayda كۈرسەت كوزاكلار -n bazaar",
	}, ""},

	{"explain", "nothing", nil, "no deployment web"},
	{"explain", "the manifest as it is", []string{"ayda кулла -f web.yaml -n bazaar"}, "no deployment web"},
	{"explain", "scaled by hand", []string{
		"sed '/replica:/d' web.yaml > fixed.yaml", "ayda кулла -f fixed.yaml -n bazaar", scaleWeb, "sleep 30",
	}, "does not ask for three"},
	{"explain", "not ready yet", []string{fixReplica, "ayda кулла -f fixed.yaml -n bazaar"}, "0 of 3 replicas"},
	{"explain", "fixed", []string{"ayda аңлат урнаштыру.spec", fixReplica, "ayda кулла -f fixed.yaml -n bazaar", "sleep 20"}, ""},

	{"breakglass", "refused", []string{scaleShop}, "annotation is missing"},
	{"breakglass", "an empty reason", []string{
		`ayda annotate урнаштыру web tatar-ncf.github.io/break-glass=" " -n shop`, scaleShop, "sleep 20",
	}, "annotation is missing"},
	{"breakglass", "the freeze taken away", []string{
		"ayda label мәйдан shop tatar-ncf.github.io/change-freeze-", scaleShop, breakGlass, "sleep 20",
	}, "no longer frozen"},
	{"breakglass", "too few", []string{breakGlass, "ayda күпәйт урнаштыру web --replicas=4 -n shop", "sleep 20"}, "asks for 4, not 5"},
	{"breakglass", "with the reason", []string{scaleShop, breakGlass, scaleShop, "sleep 20"}, ""},

	{"warn", "nothing", nil, "not \"warn\""},
	{"warn", "enforce", []string{"ayda label мәйдан bazaar tatar-ncf.github.io/change-freeze=enforce", scaleWeb}, "not \"warn\""},
	{"warn", "a change before the label", []string{scaleWeb, labelWarn}, "met the warning"},
	{"warn", "shop let go", []string{labelWarn, "ayda label мәйдан shop tatar-ncf.github.io/change-freeze=warn --overwrite", scaleWeb}, "shop is no longer frozen"},
	{"warn", "label, then change", []string{labelWarn, scaleWeb}, ""},

	{"race", "nothing", nil, "have not raced"},
	{"race", "a slow race", []string{race}, "slowest deployment took"},
	{"race", "faster, but no race since", []string{
		race, "sed 's/Seconds: 30/Seconds: 2/' menu.yaml > fast.yaml", "ayda кулла -f fast.yaml -n bazaar", "sleep 30",
	}, "menu was not a race"},
	{"race", "without the probe", []string{
		"sed '/readinessProbe/d; /httpGet/d; /path:/d; /port: 8080/d; /initialDelay/d' menu.yaml > fast.yaml", "ayda кулла -f fast.yaml -n bazaar", "sleep 90", race,
	}, "lost its readiness probe"},
	{"race", "a lower delay", []string{
		race, "sed 's/Seconds: 30/Seconds: 2/' menu.yaml > fast.yaml", "ayda кулла -f fast.yaml -n bazaar", "sleep 30", race,
	}, ""},
}

func TestAnswers(t *testing.T) {
	files := repoFiles(t)
	for _, a := range answers {
		t.Run(a.exercise+"/"+a.name, func(t *testing.T) {
			l, err := Open(a.exercise, files)
			if err != nil {
				t.Fatal(err)
			}
			var out strings.Builder
			for _, c := range a.commands {
				out.WriteString("$ " + c + "\n")
				l.Run(t.Context(), c, &out, &out)
			}
			for _, bad := range []string{"unbound variable", "command not found", "unsupported"} {
				if strings.Contains(out.String(), bad) {
					t.Errorf("the terminal stumbled: %s\n%s", bad, out.String())
				}
			}
			switch err := l.Check(); {
			case a.missing == "" && err != nil:
				t.Errorf("a right answer failed: %v\n%s", err, out.String())
			case a.missing != "" && err == nil:
				t.Errorf("a wrong answer passed\n%s", out.String())
			case a.missing != "" && !strings.Contains(err.Error(), a.missing):
				t.Errorf("the check says %q, want %q\n%s", err, a.missing, out.String())
			}
			if testing.Verbose() {
				t.Log("\n" + out.String())
			}
		})
	}
}

// Every exercise has a right answer and a wrong one in the table above.
func TestAnswersCoverTheCourse(t *testing.T) {
	for _, e := range Exercises {
		right, wrong := false, false
		for _, a := range answers {
			right = right || a.exercise == e.ID && a.missing == ""
			wrong = wrong || a.exercise == e.ID && a.missing != ""
		}
		if !right || !wrong {
			t.Errorf("%s: right answer %v, wrong answer %v", e.ID, right, wrong)
		}
	}
}

// The labs exempt from the freeze whom the chart exempts.
func TestExemptUsersAreTheCharts(t *testing.T) {
	raw, err := os.ReadFile("../../charts/tatarnetes-freeze/values.yaml")
	if err != nil {
		t.Fatal(err)
	}
	var values struct{ ExemptUsers []string }
	if err := yaml.Unmarshal(raw, &values); err != nil {
		t.Fatal(err)
	}
	if !slices.Equal(values.ExemptUsers, exemptUsers) {
		t.Errorf("chart %v, lab %v", values.ExemptUsers, exemptUsers)
	}
}

func TestComplete(t *testing.T) {
	l, err := Open("scripts", repoFiles(t))
	if err != nil {
		t.Fatal(err)
	}
	before := l.Cluster.Now()
	for line, want := range map[string]string{
		"ayda күр": "күрсәт", "ayda күрсәт куз": "кузаклар", "ayda бетер урнаштыру w -n bazaar": "", "kubectl g": "",
	} {
		got := l.Complete(t.Context(), line)
		if want == "" && len(got) > 0 || want != "" && !slices.Contains(got, want) {
			t.Errorf("%q completes to %v, want %q", line, got, want)
		}
	}
	if !l.Cluster.Now().Equal(before) || len(l.runs) > 0 {
		t.Error("a completion moved the clock or counted as a run")
	}
}
