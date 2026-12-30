// Package course is the workshop of the browser labs: each exercise sets up a
// cluster and a terminal, says what to reach, and decides from the state of the
// cluster, not from the learner's word, whether it is reached.
package course

import (
	"context"
	"fmt"
	"io"
	"maps"
	"slices"
	"strings"
	"time"
	_ "time/tzdata" // the browser has no zoneinfo

	"github.com/tatar-ncf/tatarnetes"
	"github.com/tatar-ncf/tatarnetes/freeze"

	"github.com/tatar-ncf/tatarnetes/lab/cluster"
	"github.com/tatar-ncf/tatarnetes/lab/shell"
)

// Where the project's files and the learner live.
const (
	projectDir = "/tatarnetes"
	homeDir    = "/home/alsu"
	zone       = "Europe/Moscow" // the date the freeze goes by is Kazan's
)

// Exercise is one lab.
type Exercise struct {
	ID    string   `json:"id"`
	Title string   `json:"title"`
	Goal  string   `json:"goal"`
	Steps []string `json:"steps"`
	// Day is the cluster's date, at noon in Kazan.
	Day string `json:"day"`
	// File is the manifest the learner edits, if there is one.
	File string `json:"file,omitempty"`

	env   map[string]string
	setup func(*Lab) error
	check func(*Lab) error
}

// Lab is an exercise in progress.
type Lab struct {
	Exercise *Exercise
	Cluster  *cluster.Cluster

	shell     *shell.Shell
	kubectl   *cluster.Kubectl
	runs      []run
	reads     []read
	completes bool // a completion is running: the clock stands still
}

// run is one finished ayda command, with what it asked the cluster for.
type run struct {
	args  []string
	env   map[string]string
	exit  int
	reads []read
}

type read struct{ plural, namespace string }

// Files are the project's own files, by path from the root of the repository:
// bin/, lib/, data/, locale/ and kullama/.
type Files map[string]string

// Open starts an exercise from its beginning.
func Open(id string, files Files) (*Lab, error) {
	i := slices.IndexFunc(Exercises, func(e *Exercise) bool { return e.ID == id })
	if i < 0 {
		return nil, fmt.Errorf("no exercise %q", id)
	}
	ex := Exercises[i]
	loc, err := time.LoadLocation(zone)
	if err != nil {
		return nil, fmt.Errorf("time zone: %w", err)
	}
	day, err := freeze.FixedDay(ex.Day, loc)
	if err != nil {
		return nil, fmt.Errorf("exercise %s: %w", id, err)
	}
	l := &Lab{Exercise: ex, Cluster: cluster.New(day())}
	f, err := newFreeze(loc)
	if err != nil {
		return nil, err
	}
	l.Cluster.UseFreeze(f)

	fsys := shell.NewFS(l.Cluster.Now)
	for name, text := range files {
		fsys.Write(projectDir+"/"+name, []byte(text), 0o755)
	}
	fsys.MkdirAll(homeDir)
	l.kubectl = &cluster.Kubectl{
		Cluster:  l.Cluster,
		ReadFile: func(name string) ([]byte, error) { return fsys.Read(inHome(name)) },
		OnGet:    func(plural, ns string) { l.reads = append(l.reads, read{plural, ns}) },
	}
	env := map[string]string{
		"PATH": projectDir + "/bin:/bin", "HOME": homeDir, "TZ": zone, "AYDA_LANG": "en", "AYDA_ALIF": cyrillic, "AYDA_FORCE_FUN": "1",
	}
	maps.Copy(env, ex.env)
	l.shell, err = shell.New(fsys, l.Cluster.Now, homeDir, env, map[string]shell.Command{
		"kubectl": func(_ context.Context, p *shell.Proc) int { return l.kubectl.Run(p.Args[1:], p.Stdout, p.Stderr) },
	})
	if err != nil {
		return nil, fmt.Errorf("terminal: %w", err)
	}
	l.shell.Sleep = func(d time.Duration) {
		if !l.completes {
			l.Cluster.Advance(d)
		}
	}
	l.shell.OnScript = l.finished
	if err := ex.setup(l); err != nil {
		return nil, fmt.Errorf("exercise %s: %w", id, err)
	}
	l.Cluster.Changes = nil
	return l, nil
}

// newFreeze is the project's webhook with the calendar and the messages of the
// repository, set up as the chart sets it up.
func newFreeze(loc *time.Location) (*freeze.Freeze, error) {
	raw, err := tatarnetes.Assets.ReadFile("data/holidays.tt")
	if err != nil {
		return nil, fmt.Errorf("holidays: %w", err)
	}
	cal, err := freeze.ParseHolidays(raw)
	if err != nil {
		return nil, fmt.Errorf("holidays: %w", err)
	}
	cat, err := freeze.LoadCatalog(tatarnetes.Assets)
	if err != nil {
		return nil, fmt.Errorf("catalog: %w", err)
	}
	return &freeze.Freeze{
		Calendar: cal, Catalog: cat, Location: loc, Mode: freeze.ModeEnforce,
		ExemptUsers: exemptUsers, ExemptGroups: []string{"system:nodes"}, SkipResources: []string{"events", "leases"},
	}, nil
}

// exemptUsers are the chart's; a test compares them with its values.yaml.
var exemptUsers = []string{
	"system:kube-controller-manager", "system:kube-scheduler", "system:node:*",
	"system:serviceaccount:kube-system:*", "system:serviceaccount:keda:keda-operator",
}

func inHome(name string) string {
	if strings.HasPrefix(name, "/") {
		return name
	}
	return homeDir + "/" + name
}

func (l *Lab) finished(r shell.ScriptRun) {
	reads := l.reads
	l.reads = nil
	if r.Name != "ayda" || l.completes {
		return
	}
	l.runs = append(l.runs, run{args: r.Args, env: r.Env, exit: r.Exit, reads: reads})
}

// Run runs a command line in the terminal and returns its exit code. Every
// command takes the cluster at least a second.
func (l *Lab) Run(ctx context.Context, line string, stdout, stderr io.Writer) int {
	code := l.shell.Run(ctx, line, stdout, stderr)
	l.Cluster.Advance(time.Second) //nolint:contextcheck // the simulated clock has nothing to cancel
	return code
}

// Complete returns the candidates for the last word of a line that starts with
// ayda, from ayda's own completion.
func (l *Lab) Complete(ctx context.Context, line string) []string {
	words := strings.Fields(line)
	if len(words) == 0 || words[0] != "ayda" {
		return nil
	}
	if strings.HasSuffix(line, " ") {
		words = append(words, "")
	}
	var cmd strings.Builder
	cmd.WriteString("ayda __complete")
	for _, w := range words[1:] {
		cmd.WriteString(" '" + strings.ReplaceAll(w, "'", "") + "'")
	}
	var out strings.Builder
	l.completes = true
	defer func() { l.completes = false }()
	l.shell.Run(ctx, cmd.String(), &out, io.Discard)
	return strings.Fields(out.String())
}

// Read returns a file of the learner's home directory.
func (l *Lab) Read(name string) (string, error) {
	b, err := l.shell.FS.Read(inHome(name))
	if err != nil {
		return "", fmt.Errorf("read %s: %w", name, err)
	}
	return string(b), nil
}

// Write replaces a file of the learner's home directory.
func (l *Lab) Write(name, text string) { l.shell.FS.Write(inHome(name), []byte(text), 0o644) }

// Check says whether the exercise is done; the error says what is missing.
func (l *Lab) Check() error { return l.Exercise.check(l) }

// do runs a command of the scenario itself.
func (l *Lab) do(manifest string, args ...string) error {
	k := &cluster.Kubectl{Cluster: l.Cluster, ReadFile: func(string) ([]byte, error) { return []byte(manifest), nil }}
	var out strings.Builder
	if code := k.Run(args, &out, &out); code != 0 {
		return fmt.Errorf("kubectl %s: %s", strings.Join(args, " "), out.String())
	}
	return nil
}
