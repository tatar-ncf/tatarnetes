// Package shell runs the bash scripts of Tatarnetes (bin/ayda and lib/*.sh, as
// they are in the repository) without a system under them: a shell
// interpreter written in Go, an in-memory file system, a clock that the caller
// owns, and Go versions of the text tools the scripts call. Compiled to WASM it
// is the terminal of the browser labs.
package shell

import (
	"bytes"
	"context"
	"errors"
	"fmt"
	"io"
	"io/fs"
	"maps"
	"os"
	"path"
	"regexp"
	"slices"
	"strconv"
	"strings"
	"sync"
	"time"

	"mvdan.cc/sh/v3/expand"
	"mvdan.cc/sh/v3/interp"
	"mvdan.cc/sh/v3/syntax"
)

// Proc is what a command sees when the shell runs it.
type Proc struct {
	Args   []string // Args[0] is the command's name
	Env    func(string) string
	Dir    string
	Stdin  io.Reader
	Stdout io.Writer
	Stderr io.Writer
	Shell  *Shell
}

// Command is a program of the shell; it returns the exit code.
type Command func(ctx context.Context, p *Proc) int

// Shell is one interactive session: variables, functions and the current
// directory stay between calls of Run.
type Shell struct {
	FS *FS
	// Now is the clock of date and of $SECONDS.
	Now func() time.Time
	// Sleep is what the sleep command does.
	Sleep func(time.Duration)
	// OnScript, when set, hears about every script the session ran.
	OnScript func(run ScriptRun)

	commands map[string]Command
	scripts  map[string]*syntax.File
	env      map[string]string
	started  time.Time
	runner   *interp.Runner
	out, err switchWriter

	mu   sync.Mutex // the parts of a pipeline run at the same time
	seds map[string][]sedCmd
	tmp  int
}

// ScriptRun is one finished run of a script, for the checks of the labs.
type ScriptRun struct {
	Name string
	Args []string
	Env  map[string]string
	Exit int
}

// switchWriter lets each Run of a session have writers of its own.
type switchWriter struct{ w io.Writer }

func (s *switchWriter) Write(p []byte) (int, error) {
	if s.w == nil {
		return len(p), nil
	}
	return s.w.Write(p) //nolint:wrapcheck // a transparent writer
}

// New starts a session in dir. The commands are added to the text tools the
// package has; env is the exported environment.
func New(fsys *FS, now func() time.Time, dir string, env map[string]string, commands map[string]Command) (*Shell, error) {
	s := &Shell{
		FS: fsys, Now: now, Sleep: func(time.Duration) {},
		commands: tools(), scripts: map[string]*syntax.File{}, env: maps.Clone(env), started: now(),
		seds: map[string][]sedCmd{},
	}
	maps.Copy(s.commands, commands)
	for name := range s.commands {
		// command -v and the PATH lookup of the interpreter see real files.
		fsys.Write("/bin/"+name, nil, 0o755)
	}
	r, err := s.newRunner(environ{s: s, vars: s.env}, nil, &s.out, &s.err)
	if err != nil {
		return nil, err
	}
	r.Dir = dir
	s.runner = r
	return s, nil
}

func (s *Shell) newRunner(env expand.Environ, in io.Reader, out, errw io.Writer, params ...string) (*interp.Runner, error) {
	r, err := interp.New(
		interp.Env(env),
		interp.StdIO(in, out, errw),
		interp.Params(append([]string{"--"}, params...)...),
		interp.OpenHandler(s.openHandler(out)),
		interp.StatHandler(func(ctx context.Context, name string, _ bool) (fs.FileInfo, error) {
			return s.FS.Stat(abs(ctx, name))
		}),
		interp.AccessHandler(func(ctx context.Context, name string, _ interp.AccessMode) error {
			_, err := s.FS.Stat(abs(ctx, name))
			return err
		}),
		interp.ReadDirHandler2(func(ctx context.Context, name string) ([]fs.DirEntry, error) {
			return s.FS.List(abs(ctx, name))
		}),
		interp.CallHandler(s.callHandler),
		interp.ExecHandlers(func(interp.ExecHandlerFunc) interp.ExecHandlerFunc { return s.exec }),
	)
	if err != nil {
		return nil, fmt.Errorf("shell: %w", err)
	}
	return r, nil
}

func abs(ctx context.Context, name string) string {
	return join(interp.HandlerCtx(ctx).Dir, name)
}

func join(dir, name string) string {
	if path.IsAbs(name) {
		return path.Clean(name)
	}
	return path.Join(dir, name)
}

// openHandler opens files, and /dev/fd/3 as the script's own standard output;
// see redirectFD3.
func (s *Shell) openHandler(stdout io.Writer) interp.OpenHandlerFunc {
	return func(ctx context.Context, name string, flag int, _ os.FileMode) (io.ReadWriteCloser, error) {
		if name == fd3 {
			return keepOpen{stdout}, nil
		}
		write := flag&(os.O_WRONLY|os.O_RDWR) != 0
		if !write && path.Ext(name) == ".sh" { // a script reads its libraries through here
			return s.library(abs(ctx, name))
		}
		return s.FS.open(abs(ctx, name), write, flag&os.O_TRUNC != 0)
	}
}

// library gives a sourced file the changes that script makes.
func (s *Shell) library(file string) (io.ReadWriteCloser, error) {
	f, err := s.script(file)
	if err != nil {
		return nil, err
	}
	var src bytes.Buffer
	if err := syntax.NewPrinter().Print(&src, f); err != nil {
		return nil, fmt.Errorf("%s: %w", file, err)
	}
	return library{&src}, nil
}

type library struct{ io.Reader }

func (library) Write([]byte) (int, error) { return 0, fs.ErrPermission }
func (library) Close() error              { return nil }

// guarded is the idiom that expands an array under "set -u" in old bash.
var guarded = regexp.MustCompile(`\$\{(\w+)\[@\]\+"\$\{(\w+)\[@\]\}"\}`)

// plainArrays turns ${a[@]+"${a[@]}"} into "${a[@]}". The interpreter splits
// the elements of the first at spaces and stumbles over an unset array; bash
// does neither. Without "set -u", see callHandler, both mean the same.
func plainArrays(src []byte) []byte {
	return guarded.ReplaceAllFunc(src, func(m []byte) []byte {
		if g := guarded.FindSubmatch(m); !bytes.Equal(g[1], g[2]) {
			return m
		}
		return m[bytes.IndexByte(m, '"') : len(m)-1]
	})
}

type keepOpen struct{ io.Writer }

func (keepOpen) Read([]byte) (int, error) { return 0, io.EOF }
func (keepOpen) Close() error             { return nil }

// callHandler covers the gaps of the interpreter's builtins: "command -v"
// looks on the disk of the host, and "set -u" goes for plainArrays.
func (s *Shell) callHandler(ctx context.Context, args []string) ([]string, error) {
	switch args[0] {
	case "command":
		if len(args) == 3 && args[1] == "-v" {
			where, ok := s.look(interp.HandlerCtx(ctx), args[2])
			if !ok {
				return []string{"false"}, nil
			}
			return []string{"echo", where}, nil
		}
	case "set":
		if len(args) > 1 && strings.HasPrefix(args[1], "-") {
			args = slices.Clone(args)
			args[1] = strings.Replace(args[1], "u", "", 1)
		}
	case "trap":
		return dropSignalTraps(args), nil
	case "printf":
		return starWidths(args), nil
	}
	return args, nil
}

// starWidths writes the widths of printf's %*s into the format itself.
func starWidths(args []string) []string {
	at := 1
	if len(args) > 3 && args[1] == "-v" {
		at = 3
	}
	if len(args) <= at || !strings.Contains(args[at], "*") {
		return args
	}
	var format strings.Builder
	rest := slices.Clone(args[at+1:])
	next, spec := 0, false
	for _, r := range args[at] {
		switch {
		case !spec:
			spec = r == '%'
		case r == '*' && next < len(rest):
			format.WriteString(rest[next])
			rest = slices.Delete(rest, next, next+1)
			continue
		case r == '%':
			spec = false
		case !strings.ContainsRune("-+ #0123456789.", r):
			next++
			spec = false
		}
		format.WriteRune(r)
	}
	return append(append(slices.Clone(args[:at]), format.String()), rest...)
}

// dropSignalTraps drops the traps of signals: nothing sends one here, and the
// interpreter refuses to set them. The EXIT trap works.
func dropSignalTraps(args []string) []string {
	if len(args) < 3 {
		return args
	}
	kept := args[:2:2]
	for _, sig := range args[2:] {
		if sig != "INT" && sig != "TERM" {
			kept = append(kept, sig)
		}
	}
	if len(kept) == 2 {
		return []string{"true"}
	}
	return kept
}

// Run runs one command line of the session and returns its exit code.
func (s *Shell) Run(ctx context.Context, line string, stdout, stderr io.Writer) int {
	s.out.w, s.err.w = stdout, stderr
	defer func() { s.out.w, s.err.w = nil, nil }()
	f, err := syntax.NewParser().Parse(strings.NewReader(line), "")
	if err != nil {
		fmt.Fprintf(stderr, "bash: %v\n", err)
		return 2
	}
	redirectFD3(f)
	err = s.runner.Run(ctx, f)
	code := exitCode(err, stderr)
	if s.runner.Exited() {
		// "exit" ends the session's shell, not the lab: start afresh.
		dir := s.runner.Dir
		s.runner.Reset()
		s.runner.Dir = dir
	}
	return code
}

// Var is the value of a variable of the session.
func (s *Shell) Var(name string) string {
	if v, ok := s.runner.Vars[name]; ok {
		return v.String()
	}
	return s.env[name]
}

func exitCode(err error, stderr io.Writer) int {
	if err == nil {
		return 0
	}
	if status, ok := errors.AsType[interp.ExitStatus](err); ok {
		return int(status)
	}
	fmt.Fprintf(stderr, "bash: %v\n", err)
	return 1
}

// exec runs a command: a Go one, or a script of the file system.
func (s *Shell) exec(ctx context.Context, args []string) error {
	hc := interp.HandlerCtx(ctx)
	name := args[0]
	if cmd, ok := s.commands[strings.TrimPrefix(name, "/bin/")]; ok {
		p := &Proc{
			Args: args, Dir: hc.Dir, Stdin: hc.Stdin, Stdout: hc.Stdout, Stderr: hc.Stderr, Shell: s,
			Env: func(k string) string { return hc.Env.Get(k).String() },
		}
		if p.Stdin == nil {
			p.Stdin = bytes.NewReader(nil)
		}
		return status(cmd(ctx, p))
	}
	file, found := s.look(hc, name)
	script, err := s.script(file)
	if err != nil {
		if !found || errors.Is(err, fs.ErrNotExist) {
			fmt.Fprintf(hc.Stderr, "bash: %s: command not found\n", name)
			return status(127)
		}
		fmt.Fprintf(hc.Stderr, "bash: %v\n", err)
		return status(126)
	}
	return s.runScript(ctx, hc, script, args)
}

// look finds a command: one of the shell's own, or a script by its path or in
// $PATH.
func (s *Shell) look(hc interp.HandlerContext, name string) (string, bool) {
	if _, ok := s.commands[strings.TrimPrefix(name, "/bin/")]; ok {
		return "/bin/" + path.Base(name), true
	}
	dirs := strings.Split(hc.Env.Get("PATH").String(), ":")
	if strings.Contains(name, "/") {
		dirs = []string{hc.Dir}
	}
	for _, dir := range dirs {
		file := join(dir, name)
		if fi, err := s.FS.Stat(file); err == nil && !fi.IsDir() {
			return file, true
		}
	}
	return join(hc.Dir, name), false
}

func (s *Shell) runScript(ctx context.Context, hc interp.HandlerContext, script *syntax.File, args []string) error {
	env := map[string]string{}
	hc.Env.Each(func(k string, v expand.Variable) bool {
		if v.Exported && v.IsSet() {
			env[k] = v.String()
		}
		return true
	})
	r, err := s.newRunner(environ{s: s, vars: env, started: s.Now()}, hc.Stdin, hc.Stdout, hc.Stderr, args[1:]...)
	if err != nil {
		return err
	}
	r.Dir = hc.Dir
	code := exitCode(r.Run(ctx, script), hc.Stderr)
	if s.OnScript != nil {
		s.OnScript(ScriptRun{Name: path.Base(args[0]), Args: args[1:], Env: env, Exit: code})
	}
	return status(code)
}

// script parses a script once and keeps it.
func (s *Shell) script(file string) (*syntax.File, error) {
	s.mu.Lock()
	defer s.mu.Unlock()
	if f, ok := s.scripts[file]; ok {
		return f, nil
	}
	if file == "" {
		return nil, fs.ErrNotExist
	}
	src, err := s.FS.Read(file)
	if err != nil {
		return nil, err
	}
	f, err := syntax.NewParser().Parse(bytes.NewReader(plainArrays(src)), file)
	if err != nil {
		return nil, fmt.Errorf("%s: %w", file, err)
	}
	redirectFD3(f)
	s.scripts[file] = f
	return f, nil
}

func status(code int) error {
	if code == 0 {
		return nil
	}
	return interp.ExitStatus(uint8(code)) //nolint:gosec,wrapcheck // exit codes are 0 to 255, and the interpreter wants its own type
}

// environ is an environment with the two variables bash computes itself.
type environ struct {
	s       *Shell
	vars    map[string]string
	started time.Time
}

func (e environ) Get(name string) expand.Variable {
	if name == "SECONDS" {
		from := e.started
		if from.IsZero() {
			from = e.s.started
		}
		return expand.Variable{Set: true, Kind: expand.String, Str: strconv.Itoa(int(e.s.Now().Sub(from).Seconds()))}
	}
	v, ok := e.vars[name]
	if !ok {
		return expand.Variable{}
	}
	return expand.Variable{Set: true, Exported: true, Kind: expand.String, Str: v}
}

func (e environ) Each(yield func(string, expand.Variable) bool) {
	for k := range e.vars {
		if !yield(k, e.Get(k)) {
			return
		}
	}
}

const fd3 = "/dev/fd/3"

// redirectFD3 rewrites the one idiom of the scripts that the interpreter does
// not have, a third file descriptor. ayda captures a command's stderr and lets
// its stdout through:
//
//	{ err="$(cmd 2>&1 1>&3 3>&-)"; rc=$?; } 3>&1
//
// There descriptor 3 is always the script's own stdout, so "1>&3" becomes
// "1>/dev/fd/3", which openHandler resolves to it, and the two redirections
// that open and close the descriptor go away.
func redirectFD3(f *syntax.File) {
	syntax.Walk(f, func(n syntax.Node) bool {
		stmt, ok := n.(*syntax.Stmt)
		if !ok {
			return true
		}
		kept := stmt.Redirs[:0]
		for _, rd := range stmt.Redirs {
			if rd.N != nil && rd.N.Value == "3" {
				continue
			}
			if rd.Op == syntax.DplOut && rd.Word.Lit() == "3" {
				rd.Op = syntax.RdrOut
				rd.Word = &syntax.Word{Parts: []syntax.WordPart{&syntax.Lit{Value: fd3}}}
			}
			kept = append(kept, rd)
		}
		stmt.Redirs = kept
		return true
	})
}
