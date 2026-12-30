package shell

import (
	"regexp"
	"strings"
	"unicode/utf8"
)

// compileRE turns a POSIX pattern into a Go one. Without extended it is a basic
// regular expression, where ( ) { } | + ? are plain characters until a
// backslash gives them a meaning; GNU sed and grep read it the same way.
//
//nolint:revive // flag-parameter: -E is the caller's to pass on
func compileRE(pattern string, extended bool) (*regexp.Regexp, error) {
	if !extended {
		pattern = fromBRE(pattern)
	}
	re, err := regexp.Compile("(?m)" + pattern)
	if err != nil {
		return nil, err //nolint:wrapcheck // the message names the pattern already
	}
	return re, nil
}

func fromBRE(p string) string {
	var out strings.Builder
	start := true // at the start of the pattern or of a group: * and ^ are special there
	for i := 0; i < len(p); {
		c := p[i]
		switch {
		case c == '[':
			end := bracketEnd(p, i)
			out.WriteString(p[i:end])
			i = end
		case c == '\\' && i+1 < len(p):
			i += 2
			if strings.IndexByte("(){}|+?", p[i-1]) >= 0 {
				out.WriteByte(p[i-1])
				start = p[i-1] == '(' || p[i-1] == '|'
				continue
			}
			out.WriteString(p[i-2 : i])
		case strings.IndexByte("(){}|+?", c) >= 0, c == '*' && start:
			out.WriteByte('\\')
			out.WriteByte(c)
			i++
		default:
			_, n := utf8.DecodeRuneInString(p[i:])
			out.WriteString(p[i : i+n])
			i += n
		}
		start = false
	}
	return out.String()
}

// bracketEnd is the index after the bracket expression that opens at i.
func bracketEnd(p string, i int) int {
	j := i + 1
	if j < len(p) && p[j] == '^' {
		j++
	}
	if j < len(p) && p[j] == ']' {
		j++
	}
	for ; j < len(p); j++ {
		if p[j] == '[' && j+1 < len(p) && p[j+1] == ':' {
			if k := strings.Index(p[j:], ":]"); k > 0 {
				j += k + 1
				continue
			}
		}
		if p[j] == ']' {
			return j + 1
		}
	}
	return len(p)
}

// latin1 reads bytes as characters, the way tools do under LC_ALL=C.
func latin1(b string) string {
	out := make([]rune, 0, len(b))
	for i := range len(b) {
		out = append(out, rune(b[i]))
	}
	return string(out)
}
