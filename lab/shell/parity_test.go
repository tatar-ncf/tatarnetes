package shell

import (
	"bytes"
	"context"
	"fmt"
	"io/fs"
	"maps"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"testing"
	"time"
)

const home = "/tatarnetes"

// repoFS copies the project's scripts and data into the in-memory system.
func repoFS(t *testing.T, now func() time.Time) *FS {
	t.Helper()
	fsys := NewFS(now)
	for _, dir := range []string{"bin", "lib", "data", "locale", "kullama", "tests", "scripts"} {
		root := filepath.Join("..", "..", dir)
		err := filepath.WalkDir(root, func(p string, d fs.DirEntry, err error) error {
			if err != nil || d.IsDir() {
				return err
			}
			b, err := os.ReadFile(p) //nolint:gosec // the repository's own files
			if err != nil {
				return err
			}
			rel, _ := filepath.Rel(filepath.Join("..", ".."), p)
			fsys.Write(home+"/"+filepath.ToSlash(rel), b, 0o755)
			return nil
		})
		if err != nil {
			t.Fatal(err)
		}
	}
	return fsys
}

func repoShell(t *testing.T, env map[string]string) *Shell {
	t.Helper()
	all := map[string]string{"PATH": home + "/bin:/bin", "HOME": "/home/lab", "AYDA_NO_TEA": "1"}
	maps.Copy(all, env)
	sh, err := New(repoFS(t, time.Now), time.Now, home, all, nil)
	if err != nil {
		t.Fatal(err)
	}
	return sh
}

func (s *Shell) output(t *testing.T, line string) (out, errOut string, code int) {
	t.Helper()
	var o, e bytes.Buffer
	code = s.Run(t.Context(), line, &o, &e)
	return o.String(), e.String(), code
}

// TestAydaAsInBash runs the same ayda commands in bash and in the lab's shell:
// the lab may not differ from a terminal in a single byte.
func TestAydaAsInBash(t *testing.T) {
	bash, err := exec.LookPath("bash")
	if err != nil {
		t.Skip("no bash")
	}
	root, _ := filepath.Abs("../..")
	commands := []string{
		"ayda ярдәм", "ayda сүзлек", "ayda аңлат", "ayda аңлат кузак --кыскача", "ayda аңлат күләм --кыскача",
		"ayda аңлат pod --brief", "ayda аңлат юк-нәрсә --кыскача", "ayda аңлат бүлүче.spec", "ayda zzz",
		"ayda __complete күр", "ayda __complete kür", "ayda __complete күрсәт к", "ayda __complete аңлат куз",
		"ayda күрсәт кузаклар", "ayda kürsät kuzaklar -A", "ayda сабантуй", "ayda сабантуй --timeout=5x web",
		"ayda сабантуй --юк web", "ayda чәй", "ayda версия",
	}
	for _, script := range []string{"cyrl", "latin", "arab"} {
		for _, lang := range []string{"tt", "en"} {
			env := map[string]string{"AYDA_ALIF": script, "AYDA_LANG": lang, "AYDA_KUBECTL": "/nonexistent"}
			sh := repoShell(t, env)
			for _, c := range commands {
				cmd := exec.CommandContext(t.Context(), bash, "-c", c)
				cmd.Dir = root
				cmd.Env = []string{"PATH=" + root + "/bin:" + os.Getenv("PATH"), "HOME=" + t.TempDir(), "AYDA_NO_TEA=1", "LC_ALL=C.UTF-8"}
				for k, v := range env {
					cmd.Env = append(cmd.Env, k+"="+v)
				}
				var o, e bytes.Buffer
				cmd.Stdout, cmd.Stderr = &o, &e
				_ = cmd.Run()
				gotOut, gotErr, code := sh.output(t, c)
				if gotOut != o.String() || !sameErrors(c, gotErr, e.String()) || code != cmd.ProcessState.ExitCode() {
					t.Errorf("[%s %s] %s\nbash (%d):\n%s%s\nlab (%d):\n%s%s", script, lang, c,
						cmd.ProcessState.ExitCode(), o.String(), e.String(), code, gotOut, gotErr)
				}
			}
		}
	}
}

// sameErrors compares two error outputs. A command nobody knows gets a random
// line of data/curses.tt, so there one line may differ.
func sameErrors(command, a, b string) bool {
	x, y := strings.Split(a, "\n"), strings.Split(b, "\n")
	if len(x) != len(y) {
		return false
	}
	differ := 0
	for i := range x {
		if x[i] != y[i] {
			differ++
		}
	}
	return differ == 0 || differ == 1 && command == "ayda zzz"
}

// TestArgumentsAsInBash looks at what reaches kubectl: every argument, spaces
// included, and nothing else.
func TestArgumentsAsInBash(t *testing.T) {
	bash, err := exec.LookPath("bash")
	if err != nil {
		t.Skip("no bash")
	}
	root, _ := filepath.Abs("../..")
	bin := t.TempDir()
	script := "#!" + bash + "\nprintf '[%s]' \"$@\"\nprintf '\\n'\nprintf 'broken\\n' >&2\nexit 3\n"
	if err := os.WriteFile(bin+"/kubectl", []byte(script), 0o755); err != nil {
		t.Fatal(err)
	}
	sh, err := New(repoFS(t, time.Now), time.Now, home, map[string]string{
		"PATH": home + "/bin", "HOME": "/home/lab", "AYDA_NO_TEA": "1", "AYDA_FUN": "0", "AYDA_LANG": "en",
	}, map[string]Command{"kubectl": func(_ context.Context, p *Proc) int {
		for _, a := range p.Args[1:] {
			fmt.Fprintf(p.Stdout, "[%s]", a)
		}
		fmt.Fprintln(p.Stdout)
		fmt.Fprintln(p.Stderr, "broken")
		return 3
	}})
	if err != nil {
		t.Fatal(err)
	}
	for _, c := range []string{
		`ayda annotate урнаштыру web reason="INC-42: payments  down" -n shop`, `ayda күрсәт кузаклар`, `ayda аңлат кузак.spec --recursive`, `ayda бетер кузак '*' ""`,
		`ayda get pods -o custom-columns='A:.a[?(@.b=="c d")].e' -A`,
	} {
		cmd := exec.CommandContext(t.Context(), bash, "-c", c)
		cmd.Env = []string{"PATH=" + root + "/bin:" + bin + ":" + os.Getenv("PATH"), "HOME=" + bin, "AYDA_NO_TEA=1", "AYDA_FUN=0", "AYDA_LANG=en", "LC_ALL=C.UTF-8"}
		var o, e bytes.Buffer
		cmd.Stdout, cmd.Stderr = &o, &e
		_ = cmd.Run()
		out, errOut, code := sh.output(t, c)
		if out != o.String() || code != cmd.ProcessState.ExitCode() || !strings.Contains(errOut, "broken") {
			t.Errorf("%s\nbash (%d): %slab (%d): %s%s", c, cmd.ProcessState.ExitCode(), o.String(), code, out, errOut)
		}
	}
}
