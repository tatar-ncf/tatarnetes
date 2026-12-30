package shell

import (
	"context"
	"errors"
	"fmt"
	"regexp"
	"strconv"
	"strings"
	"unicode/utf8"
)

// sedCmd is one command of a sed script: [address]function.
type sedCmd struct {
	line   int            // address: a line number, 0 for none
	last   bool           // address: $
	match  *regexp.Regexp // address: /re/
	negate bool
	fn     byte // s, d or p

	literal string // s: the pattern when it has no special characters
	re      *regexp.Regexp
	repl    string
	global  bool
	print   bool
}

var errSed = errors.New("unsupported sed script")

// sedTool is sed with what the scripts use: s with g and p, d, p, addresses,
// -n, -e and -E.
func sedTool(_ context.Context, p *Proc) int {
	var scripts, files []string
	quiet, extended := false, false
	for i := 1; i < len(p.Args); i++ {
		switch a := p.Args[i]; {
		case a == "-e" && i+1 < len(p.Args):
			i++
			scripts = append(scripts, p.Args[i])
		case a == "-n":
			quiet = true
		case a == "-E" || a == "-r":
			extended = true
		case len(scripts) == 0:
			scripts = append(scripts, a)
		default:
			files = append(files, a)
		}
	}
	cmds, err := p.Shell.sedScript(strings.Join(scripts, "\n"), extended)
	if err != nil {
		return p.fail(1, "%v", err)
	}
	text, code := p.input(files)
	lines, tail := splitLines(text)
	var out strings.Builder
	for i, line := range lines {
		end := "\n"
		if i == len(lines)-1 {
			end = tail
		}
		line, extra, deleted := sedLine(cmds, line, i+1, i == len(lines)-1)
		for range extra {
			out.WriteString(line + end)
		}
		if !quiet && !deleted {
			out.WriteString(line + end)
		}
	}
	p.print(out.String())
	return code
}

// sedLine runs the commands on one line; extra is how often p printed it.
//
//nolint:revive // flag-parameter: $ is an address like a number
func sedLine(cmds []sedCmd, line string, n int, last bool) (out string, extra int, deleted bool) {
	for i := range cmds {
		c := &cmds[i]
		if c.applies(line, n, last) == c.negate {
			continue
		}
		switch c.fn {
		case 'd':
			return line, extra, true
		case 'p':
			extra++
		case 's':
			replaced, ok := c.substitute(line)
			line = replaced
			if ok && c.print {
				extra++
			}
		}
	}
	return line, extra, false
}

func (c *sedCmd) applies(line string, n int, last bool) bool {
	switch {
	case c.line > 0:
		return n == c.line
	case c.last:
		return last
	case c.match != nil:
		return c.match.MatchString(line)
	}
	return true
}

func (c *sedCmd) substitute(line string) (string, bool) {
	n := 1
	if c.global {
		n = -1
	}
	if c.re == nil {
		if !strings.Contains(line, c.literal) {
			return line, false
		}
		return strings.Replace(line, c.literal, c.repl, n), true
	}
	ms := c.re.FindAllStringSubmatchIndex(line, n)
	if ms == nil {
		return line, false
	}
	var out strings.Builder
	at := 0
	for _, m := range ms {
		out.WriteString(line[at:m[0]])
		out.Write(c.re.ExpandString(nil, c.repl, line, m))
		at = m[1]
	}
	out.WriteString(line[at:])
	return out.String(), true
}

// sedScript parses a script once: the transliteration of lib/alif.sh is
// seventy substitutions, and one answer runs it dozens of times.
func (s *Shell) sedScript(src string, extended bool) ([]sedCmd, error) {
	key := strconv.FormatBool(extended) + src
	s.mu.Lock()
	defer s.mu.Unlock()
	if c, ok := s.seds[key]; ok {
		return c, nil
	}
	var cmds []sedCmd
	rest := src
	for {
		rest = strings.TrimLeft(rest, " \t\n;")
		if rest == "" {
			break
		}
		c, after, err := parseSed(rest, extended)
		if err != nil {
			return nil, err
		}
		cmds = append(cmds, c)
		rest = after
	}
	s.seds[key] = cmds
	return cmds, nil
}

func parseSed(src string, extended bool) (c sedCmd, rest string, err error) {
	rest = src
	switch rest[0] {
	case '$':
		c.last, rest = true, rest[1:]
	case '/':
		pattern, after, ok := cutDelim(rest[1:], "/")
		if !ok {
			return c, "", fmt.Errorf("%w: %s", errSed, src)
		}
		if c.match, err = compileRE(pattern, extended); err != nil {
			return c, "", err
		}
		rest = after
	default:
		digits := len(rest) - len(strings.TrimLeft(rest, "0123456789"))
		c.line, _ = strconv.Atoi(rest[:digits])
		rest = rest[digits:]
	}
	if strings.HasPrefix(rest, "!") {
		c.negate, rest = true, rest[1:]
	}
	if rest == "" || strings.IndexByte("sdp", rest[0]) < 0 {
		return c, "", fmt.Errorf("%w: %s", errSed, src)
	}
	c.fn, rest = rest[0], rest[1:]
	if c.fn != 's' {
		return c, rest, nil
	}
	return parseSubstitution(c, rest, src, extended)
}

func parseSubstitution(c sedCmd, rest, src string, extended bool) (sedCmd, string, error) {
	_, n := utf8.DecodeRuneInString(rest)
	delim := rest[:n]
	pattern, rest, ok := cutDelim(rest[n:], delim)
	repl, rest, ok2 := cutDelim(rest, delim)
	if !ok || !ok2 {
		return c, "", fmt.Errorf("%w: %s", errSed, src)
	}
	for ; rest != "" && (rest[0] == 'g' || rest[0] == 'p'); rest = rest[1:] {
		c.global = c.global || rest[0] == 'g'
		c.print = c.print || rest[0] == 'p'
	}
	if !strings.ContainsAny(pattern, `\.*[]^$(){}|+?`) && !strings.ContainsAny(repl, `\&`) {
		c.literal, c.repl = pattern, repl
		return c, rest, nil
	}
	re, err := compileRE(pattern, extended)
	c.re, c.repl = re, sedReplacement(repl)
	return c, rest, err
}

// cutDelim splits at the first delimiter that is neither escaped nor inside a
// bracket expression.
func cutDelim(s, delim string) (before, after string, ok bool) {
	var out strings.Builder
	for i := 0; i < len(s); {
		switch {
		case strings.HasPrefix(s[i:], delim):
			return out.String(), s[i+len(delim):], true
		case s[i] == '\\' && i+1 < len(s):
			if strings.HasPrefix(s[i+1:], delim) {
				out.WriteString(delim)
				i += 1 + len(delim)
				continue
			}
			out.WriteString(s[i : i+2])
			i += 2
		default:
			out.WriteByte(s[i])
			i++
		}
	}
	return "", "", false
}

// sedReplacement turns \1 and & into the template of regexp.Expand.
func sedReplacement(r string) string {
	var out strings.Builder
	for i := 0; i < len(r); i++ {
		switch c := r[i]; {
		case c == '&':
			out.WriteString("${0}")
		case c == '$':
			out.WriteString("$$")
		case c == '\\' && i+1 < len(r):
			i++
			switch {
			case r[i] >= '0' && r[i] <= '9':
				out.WriteString("${" + r[i:i+1] + "}")
			case r[i] == 'n':
				out.WriteByte('\n')
			default:
				out.WriteByte(r[i])
			}
		default:
			out.WriteByte(c)
		}
	}
	return out.String()
}
