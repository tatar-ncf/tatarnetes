package shell

import (
	"context"
	"errors"
	"fmt"
	"io"
	"path"
	"regexp"
	"slices"
	"strconv"
	"strings"
	"time"
	"unicode/utf8"

	"github.com/benhoyt/goawk/interp"
	"github.com/benhoyt/goawk/parser"
)

// tools are the programs of coreutils, grep, sed and awk that the scripts call,
// with the options they use.
func tools() map[string]Command {
	return map[string]Command{
		"awk": awkTool, "basename": pathTool(path.Base), "cat": catTool, "cut": cutTool, "date": dateTool,
		"dirname": pathTool(path.Dir), "env": envTool, "grep": grepTool, "head": headTool, "kill": quietTool(0),
		"ls": lsTool, "mkdir": mkdirTool, "mktemp": mktempTool, "paste": pasteTool, "readlink": quietTool(1),
		"rm": rmTool, "sed": sedTool, "seq": seqTool, "sleep": sleepTool, "sort": sortTool, "stty": quietTool(1),
		"tail": tailTool, "tee": teeTool, "touch": touchTool, "tr": trTool, "uniq": uniqTool, "wc": wcTool,
	}
}

func (p *Proc) print(s string) { _, _ = io.WriteString(p.Stdout, s) }

func (p *Proc) fail(code int, format string, args ...any) int {
	fmt.Fprintf(p.Stderr, path.Base(p.Args[0])+": "+format+"\n", args...)
	return code
}

// input is the text of the files, or of stdin when there are none. The code is
// 1 when a file is missing; the others are still read.
func (p *Proc) input(files []string) (text string, code int) {
	if len(files) == 0 {
		b, _ := io.ReadAll(p.Stdin)
		return string(b), 0
	}
	var out strings.Builder
	for _, f := range files {
		if f == "-" {
			b, _ := io.ReadAll(p.Stdin)
			out.Write(b)
			continue
		}
		b, err := p.Shell.FS.Read(join(p.Dir, f))
		if err != nil {
			code = p.fail(1, "%s: No such file or directory", f)
			continue
		}
		out.Write(b)
	}
	return out.String(), code
}

// splitLines cuts text into lines; tail is what follows the last one, "\n" or "".
func splitLines(text string) (lines []string, tail string) {
	if text == "" {
		return nil, ""
	}
	if strings.HasSuffix(text, "\n") {
		text, tail = text[:len(text)-1], "\n"
	}
	return strings.Split(text, "\n"), tail
}

func joinLines(lines []string) string {
	if len(lines) == 0 {
		return ""
	}
	return strings.Join(lines, "\n") + "\n"
}

// options splits arguments into single-letter options and operands; valued
// lists the letters that take a value. "-20" is the option "n" of head and tail.
func options(args []string, valued string) (opts map[string][]string, rest []string) {
	opts = map[string][]string{}
	for i := 1; i < len(args); i++ {
		a := args[i]
		if a == "--" {
			return opts, append(rest, args[i+1:]...)
		}
		if len(a) < 2 || a[0] != '-' {
			rest = append(rest, a)
			continue
		}
		if a[1] >= '0' && a[1] <= '9' && strings.Contains(valued, "n") {
			opts["n"] = append(opts["n"], a[1:])
			continue
		}
		for j := 1; j < len(a); j++ {
			k := a[j : j+1]
			if !strings.Contains(valued, k) {
				opts[k] = append(opts[k], "")
				continue
			}
			v := a[j+1:]
			if v == "" && i+1 < len(args) {
				i++
				v = args[i]
			}
			opts[k] = append(opts[k], v)
			break
		}
	}
	return opts, rest
}

func has(opts map[string][]string, k string) bool { return len(opts[k]) > 0 }

func last(opts map[string][]string, k, def string) string {
	if v := opts[k]; len(v) > 0 {
		return v[len(v)-1]
	}
	return def
}

func quietTool(code int) Command { return func(context.Context, *Proc) int { return code } }

func pathTool(f func(string) string) Command {
	return func(_ context.Context, p *Proc) int {
		if len(p.Args) < 2 {
			return p.fail(1, "missing operand")
		}
		p.print(f(p.Args[1]) + "\n")
		return 0
	}
}

func catTool(_ context.Context, p *Proc) int {
	text, code := p.input(p.Args[1:])
	p.print(text)
	return code
}

func awkTool(_ context.Context, p *Proc) int {
	cfg := &interp.Config{
		Output: p.Stdout, Error: p.Stderr, Argv0: "awk", Chars: true,
		NoExec: true, NoFileReads: true, NoFileWrites: true, Environ: []string{},
	}
	args := p.Args[1:]
	for len(args) > 1 && strings.HasPrefix(args[0], "-") {
		switch {
		case args[0] == "-v":
			k, v, _ := strings.Cut(args[1], "=")
			cfg.Vars = append(cfg.Vars, k, v)
			args = args[2:]
		case strings.HasPrefix(args[0], "-F"):
			sep := args[0][2:]
			args = args[1:]
			if sep == "" {
				sep, args = args[0], args[1:]
			}
			cfg.Vars = append(cfg.Vars, "FS", sep)
		default:
			return p.fail(2, "unknown option %s", args[0])
		}
	}
	if len(args) == 0 {
		return p.fail(2, "no program")
	}
	prog, err := parser.ParseProgram([]byte(args[0]), nil)
	if err != nil {
		return p.fail(2, "%v", err)
	}
	text, _ := p.input(args[1:])
	cfg.Stdin = strings.NewReader(text)
	code, err := interp.ExecProgram(prog, cfg)
	if err != nil {
		return p.fail(2, "%v", err)
	}
	return code
}

func grepTool(_ context.Context, p *Proc) int {
	opts, rest := options(p.Args, "e")
	pattern := last(opts, "e", "")
	if !has(opts, "e") {
		if len(rest) == 0 {
			return p.fail(2, "no pattern")
		}
		pattern, rest = rest[0], rest[1:]
	}
	text, _ := p.input(rest)
	if p.Env("LC_ALL") == "C" {
		pattern, text = latin1(pattern), latin1(text)
	}
	re, err := grepPattern(pattern, opts)
	if err != nil {
		return p.fail(2, "%v", err)
	}
	lines, _ := splitLines(text)
	var out []string
	hits := 0
	for i, line := range lines {
		if re.MatchString(line) == has(opts, "v") {
			continue
		}
		hits++
		switch {
		case has(opts, "o"):
			out = append(out, slices.DeleteFunc(re.FindAllString(line, -1), func(s string) bool { return s == "" })...)
		case has(opts, "n"):
			out = append(out, strconv.Itoa(i+1)+":"+line)
		default:
			out = append(out, line)
		}
	}
	switch {
	case has(opts, "c"):
		p.print(strconv.Itoa(hits) + "\n")
	case !has(opts, "q"):
		p.print(joinLines(out))
	}
	if hits == 0 {
		return 1
	}
	return 0
}

func grepPattern(pattern string, opts map[string][]string) (*regexp.Regexp, error) {
	if has(opts, "F") {
		pattern = regexp.QuoteMeta(pattern)
	} else if !has(opts, "E") {
		pattern = fromBRE(pattern)
	}
	if has(opts, "x") {
		pattern = "^(?:" + pattern + ")$"
	}
	if has(opts, "i") {
		pattern = "(?i)" + pattern
	}
	return compileRE(pattern, true)
}

func cutTool(_ context.Context, p *Proc) int {
	opts, rest := options(p.Args, "dfc")
	text, code := p.input(rest)
	delim := last(opts, "d", "\t")
	from, to, err := cutRange(last(opts, "f", last(opts, "c", "")))
	if err != nil {
		return p.fail(1, "%v", err)
	}
	lines, _ := splitLines(text)
	for i, line := range lines {
		if has(opts, "c") {
			r := []rune(line)
			lines[i] = string(r[min(from-1, len(r)):min(to, len(r))])
			continue
		}
		if f := strings.Split(line, delim); len(f) > 1 {
			lines[i] = strings.Join(f[min(from-1, len(f)):min(to, len(f))], delim)
		}
	}
	p.print(joinLines(lines))
	return code
}

// cutRange reads N, N-, -M and N-M.
func cutRange(s string) (from, to int, err error) {
	a, b, ranged := strings.Cut(s, "-")
	from, to = 1, int(^uint(0)>>1)
	if a != "" {
		if from, err = strconv.Atoi(a); err != nil {
			return 0, 0, fmt.Errorf("invalid list: %w", err)
		}
	}
	switch {
	case !ranged:
		to = from
	case b != "":
		if to, err = strconv.Atoi(b); err != nil {
			return 0, 0, fmt.Errorf("invalid list: %w", err)
		}
	}
	return from, to, nil
}

func headTool(_ context.Context, p *Proc) int {
	return ends(p, func(lines []string, n int) []string { return lines[:min(n, len(lines))] })
}

func tailTool(_ context.Context, p *Proc) int {
	return ends(p, func(lines []string, n int) []string { return lines[max(0, len(lines)-n):] })
}

func ends(p *Proc, pick func([]string, int) []string) int {
	opts, rest := options(p.Args, "nc")
	n, err := strconv.Atoi(last(opts, "n", "10"))
	if err != nil {
		return p.fail(1, "invalid number of lines: %v", err)
	}
	text, code := p.input(rest)
	lines, _ := splitLines(text)
	p.print(joinLines(pick(lines, n)))
	return code
}

func pasteTool(_ context.Context, p *Proc) int {
	opts, rest := options(p.Args, "d")
	text, code := p.input(rest)
	lines, _ := splitLines(text)
	if has(opts, "s") {
		lines = []string{strings.Join(lines, last(opts, "d", "\t"))}
	}
	p.print(joinLines(lines))
	return code
}

func uniqTool(_ context.Context, p *Proc) int {
	text, code := p.input(p.Args[1:])
	lines, _ := splitLines(text)
	p.print(joinLines(slices.Compact(lines)))
	return code
}

func wcTool(_ context.Context, p *Proc) int {
	opts, rest := options(p.Args, "")
	text, code := p.input(rest)
	n := strings.Count(text, "\n")
	switch {
	case has(opts, "c"):
		n = len(text)
	case has(opts, "m"):
		n = utf8.RuneCountInString(text)
	case has(opts, "w"):
		n = len(strings.Fields(text))
	}
	p.print(strconv.Itoa(n) + "\n")
	return code
}

// trTool translates or deletes characters; bytes under LC_ALL=C.
func trTool(_ context.Context, p *Proc) int {
	opts, rest := options(p.Args, "")
	if len(rest) == 0 {
		return p.fail(1, "missing operand")
	}
	text, _ := p.input(nil)
	bytewise := p.Env("LC_ALL") == "C"
	if bytewise {
		text = latin1(text)
	}
	from := trSet(rest[0])
	var to []rune
	if len(rest) > 1 {
		to = trSet(rest[1])
	}
	out := strings.Map(func(r rune) rune {
		i := slices.Index(from, r)
		switch {
		case i < 0:
			return r
		case has(opts, "d") || len(to) == 0:
			return -1
		}
		return to[min(i, len(to)-1)]
	}, text)
	if bytewise {
		raw := make([]byte, 0, len(out))
		for _, r := range out {
			raw = append(raw, byte(r)) //nolint:gosec // latin1 made every rune from a byte
		}
		out = string(raw)
	}
	p.print(out)
	return 0
}

var octal = regexp.MustCompile(`\\[0-7]{3}|\\n|\\t`)

// trSet expands escapes and ranges: 'a-z', '\200-\277', '\n'.
func trSet(s string) []rune {
	s = octal.ReplaceAllStringFunc(s, func(e string) string {
		switch e {
		case `\n`:
			return "\n"
		case `\t`:
			return "\t"
		}
		n, _ := strconv.ParseUint(e[1:], 8, 8)
		return string(rune(n))
	})
	in := []rune(s)
	var out []rune
	for i := 0; i < len(in); i++ {
		if i+2 < len(in) && in[i+1] == '-' {
			for r := in[i]; r <= in[i+2]; r++ {
				out = append(out, r)
			}
			i += 2
			continue
		}
		out = append(out, in[i])
	}
	return out
}

// seqTool is seq LAST or seq FIRST LAST.
func seqTool(_ context.Context, p *Proc) int {
	n := []int{1}
	for _, a := range p.Args[1:] {
		v, err := strconv.Atoi(a)
		if err != nil {
			return p.fail(1, "invalid argument: %v", err)
		}
		n = append(n, v)
	}
	if len(n) == 1 {
		return p.fail(1, "missing operand")
	}
	for i := n[len(n)-2]; i <= n[len(n)-1]; i++ {
		p.print(strconv.Itoa(i) + "\n")
	}
	return 0
}

func sleepTool(_ context.Context, p *Proc) int {
	for _, a := range p.Args[1:] {
		if a != "" && a[len(a)-1] >= '0' && a[len(a)-1] <= '9' {
			a += "s"
		}
		d, err := time.ParseDuration(a)
		if err != nil {
			return p.fail(1, "invalid time interval: %v", err)
		}
		p.Shell.Sleep(d)
	}
	return 0
}

// dateTool prints the session's clock: date [-u] [+FORMAT]. TZ picks the zone.
func dateTool(_ context.Context, p *Proc) int {
	now := p.Shell.Now()
	format := "+%a %b %d %H:%M:%S %Z %Y"
	zone := p.Env("TZ")
	for _, a := range p.Args[1:] {
		switch {
		case a == "-u":
			zone = "UTC"
		case strings.HasPrefix(a, "+"):
			format = a
		default:
			return p.fail(1, "unsupported argument %s", a)
		}
	}
	if loc, err := time.LoadLocation(zone); err == nil && zone != "" {
		now = now.In(loc)
	}
	p.print(strftime(format[1:], now) + "\n")
	return 0
}

var dateVerbs = map[byte]string{
	'Y': "2006", 'm': "01", 'd': "02", 'H': "15", 'M': "04", 'S': "05", 'F': "2006-01-02", 'T': "15:04:05",
	'a': "Mon", 'A': "Monday", 'b': "Jan", 'B': "January", 'Z': "MST", 'z': "-0700", 'y': "06", 'j': "002",
}

func strftime(format string, t time.Time) string {
	var out strings.Builder
	for i := 0; i < len(format); i++ {
		if format[i] != '%' || i+1 == len(format) {
			out.WriteByte(format[i])
			continue
		}
		i++
		switch c := format[i]; c {
		case 's':
			out.WriteString(strconv.FormatInt(t.Unix(), 10))
		case 'u':
			out.WriteString(strconv.Itoa((int(t.Weekday())+6)%7 + 1))
		case '%':
			out.WriteByte('%')
		default:
			out.WriteString(t.Format(dateVerbs[c]))
		}
	}
	return out.String()
}

func envTool(ctx context.Context, p *Proc) int {
	_ = ctx
	var out []string
	for _, k := range []string{"AYDA_ALIF", "AYDA_LANG", "HOME", "PATH", "TZ"} {
		out = append(out, k+"="+p.Env(k))
	}
	p.print(joinLines(out))
	return 0
}

func mkdirTool(_ context.Context, p *Proc) int {
	_, rest := options(p.Args, "m")
	for _, d := range rest {
		p.Shell.FS.MkdirAll(join(p.Dir, d))
	}
	return 0
}

func touchTool(_ context.Context, p *Proc) int {
	for _, f := range p.Args[1:] {
		if _, err := p.Shell.FS.Stat(join(p.Dir, f)); err != nil {
			p.Shell.FS.Write(join(p.Dir, f), nil, 0o644)
		}
	}
	return 0
}

func rmTool(_ context.Context, p *Proc) int {
	opts, rest := options(p.Args, "")
	code := 0
	for _, f := range rest {
		if _, err := p.Shell.FS.Stat(join(p.Dir, f)); err != nil && !has(opts, "f") {
			code = p.fail(1, "cannot remove '%s': No such file or directory", f)
		}
		p.Shell.FS.Remove(join(p.Dir, f))
	}
	return code
}

func lsTool(_ context.Context, p *Proc) int {
	_, rest := options(p.Args, "")
	if len(rest) == 0 {
		rest = []string{"."}
	}
	for _, d := range rest {
		fi, err := p.Shell.FS.Stat(join(p.Dir, d))
		if err != nil {
			return p.fail(2, "cannot access '%s': No such file or directory", d)
		}
		if !fi.IsDir() {
			p.print(d + "\n")
			continue
		}
		entries, _ := p.Shell.FS.List(join(p.Dir, d))
		for _, e := range entries {
			p.print(e.Name() + "\n")
		}
	}
	return 0
}

func mktempTool(_ context.Context, p *Proc) int {
	opts, _ := options(p.Args, "p")
	p.Shell.mu.Lock()
	p.Shell.tmp++
	name := fmt.Sprintf("/tmp/tmp.%06d", p.Shell.tmp)
	p.Shell.mu.Unlock()
	if has(opts, "d") {
		p.Shell.FS.MkdirAll(name)
	} else {
		p.Shell.FS.Write(name, nil, 0o600)
	}
	p.print(name + "\n")
	return 0
}

func teeTool(_ context.Context, p *Proc) int {
	text, _ := p.input(nil)
	for _, f := range p.Args[1:] {
		p.Shell.FS.Write(join(p.Dir, f), []byte(text), 0o644)
	}
	p.print(text)
	return 0
}

// sortKey is one -k option: fields from to to, compared as text or numbers.
type sortKey struct {
	from, to         int
	numeric, reverse bool
}

var errSortKey = errors.New("unsupported sort key")

func parseSortKey(s string) (sortKey, error) {
	k := sortKey{numeric: strings.Contains(s, "n"), reverse: strings.Contains(s, "r")}
	a, b, ranged := strings.Cut(strings.Trim(s, "nr"), ",")
	var err error
	if k.from, err = strconv.Atoi(a); err != nil {
		return k, fmt.Errorf("%w: %s", errSortKey, s)
	}
	k.to = int(^uint(0) >> 1)
	if ranged {
		if k.to, err = strconv.Atoi(b); err != nil {
			return k, fmt.Errorf("%w: %s", errSortKey, s)
		}
	}
	return k, nil
}

func (k sortKey) of(line string) string {
	f := strings.Fields(line)
	if k.from > len(f) {
		return ""
	}
	return strings.Join(f[k.from-1:min(k.to, len(f))], " ")
}

func (k sortKey) compare(a, b string) int {
	c := strings.Compare(k.of(a), k.of(b))
	if k.numeric {
		x, _ := strconv.ParseFloat(k.of(a), 64)
		y, _ := strconv.ParseFloat(k.of(b), 64)
		c = int(max(-1, min(1, (x-y)*1e9)))
	}
	if k.reverse {
		return -c
	}
	return c
}

func sortTool(_ context.Context, p *Proc) int {
	opts, rest := options(p.Args, "kt")
	var keys []sortKey
	for _, s := range opts["k"] {
		k, err := parseSortKey(s)
		if err != nil {
			return p.fail(2, "%v", err)
		}
		keys = append(keys, k)
	}
	if len(keys) == 0 {
		keys = []sortKey{{from: 1, to: int(^uint(0) >> 1), numeric: has(opts, "n"), reverse: has(opts, "r")}}
	}
	text, code := p.input(rest)
	lines, _ := splitLines(text)
	slices.SortStableFunc(lines, func(a, b string) int {
		for _, k := range keys {
			if c := k.compare(a, b); c != 0 {
				return c
			}
		}
		return strings.Compare(a, b)
	})
	if has(opts, "u") {
		lines = slices.Compact(lines)
	}
	p.print(joinLines(lines))
	return code
}
