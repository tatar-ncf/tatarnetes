package cluster

import (
	_ "embed"
	"encoding/json"
	"fmt"
	"slices"
	"strings"
	"sync"
	"unicode/utf8"
)

// schemaJSON is cut by hack/trim-openapi.py from the OpenAPI of a Kubernetes
// 1.38 API server.
//
//go:embed schema.json
var schemaJSON []byte

type openAPI struct {
	Kinds map[string]struct{ Group, Kind, Version, Ref string }
	Defs  map[string]*schema
}

type schema struct {
	Description string
	Type        string
	Ref         string
	Enum        []string
	Required    []string
	Items       *schema
	Map         *schema
	Properties  map[string]*schema
	Any         bool `json:"x-kubernetes-int-or-string"`
}

var loadSchema = sync.OnceValues(func() (*openAPI, error) {
	var s openAPI
	if err := json.Unmarshal(schemaJSON, &s); err != nil {
		return nil, fmt.Errorf("schema.json: %w", err)
	}
	return &s, nil
})

func (a *openAPI) resolve(s *schema) *schema {
	if s != nil && s.Ref != "" {
		return a.Defs[s.Ref]
	}
	return s
}

// unknownFields lists the fields of an object that its schema does not have, as
// the API server's strict decoding names them.
func (a *openAPI) unknownFields(plural string, o Object) []string {
	var out []string
	a.walk(a.Defs[a.Kinds[plural].Ref], map[string]any(o), "", &out)
	return out
}

func (a *openAPI) walk(s *schema, v any, at string, out *[]string) {
	s = a.resolve(s)
	if s == nil {
		return
	}
	switch x := v.(type) {
	case []any:
		for i, e := range x {
			a.walk(s.Items, e, fmt.Sprintf("%s[%d]", at, i), out)
		}
	case map[string]any:
		for _, k := range sortedKeys(x) {
			sub := strings.TrimPrefix(at+"."+k, ".")
			switch p := s.Properties[k]; {
			case p != nil:
				a.walk(p, x[k], sub, out)
			case s.Map != nil:
				a.walk(s.Map, x[k], sub, out)
			case s.Properties != nil:
				*out = append(*out, fmt.Sprintf("unknown field %q", sub))
			}
		}
	}
}

// explain prints what kubectl explain prints for a dotted path such as
// deployments.spec.template.
func (a *openAPI) explain(path string) (string, error) {
	head, rest, _ := strings.Cut(path, ".")
	k, ok := findKind(head)
	if !ok {
		return "", fmt.Errorf("the server doesn't have a resource type %q", head)
	}
	gvk := a.Kinds[k.Plural]
	var out strings.Builder
	if gvk.Group != "" {
		out.WriteString("GROUP:      " + gvk.Group + "\n")
	}
	out.WriteString("KIND:       " + gvk.Kind + "\nVERSION:    " + gvk.Version + "\n\n")

	s := &schema{Ref: gvk.Ref}
	for rest != "" {
		var field string
		field, rest, _ = strings.Cut(rest, ".")
		next := a.field(s, field)
		if next == nil {
			return "", fmt.Errorf("field %q does not exist", field)
		}
		s = next
		if rest == "" {
			out.WriteString("FIELD: " + field + " <" + a.typeOf(s) + ">\n")
			if len(s.Enum) > 0 {
				out.WriteString("ENUM:\n    " + strings.Join(quoteEmpty(s.Enum), "\n    "))
			}
			out.WriteString("\n\n")
		}
	}
	out.WriteString("DESCRIPTION:\n")
	text := a.describe(s)
	if text == "" {
		text = "<empty>"
	}
	out.WriteString(indent(wrap(text, 76), 4) + "\n")
	if fields := a.fields(s); fields != "" {
		out.WriteString("FIELDS:\n" + fields)
	}
	return out.String() + "\n", nil
}

// field steps into a property, through lists and maps.
func (a *openAPI) field(s *schema, name string) *schema {
	for s = a.resolve(s); s != nil; s = a.resolve(s) {
		if p := s.Properties[name]; p != nil {
			return p
		}
		if s.Items != nil {
			s = s.Items
		} else {
			s = s.Map
		}
	}
	return nil
}

func (a *openAPI) describe(s *schema) string {
	own := ""
	if s.Ref != "" && s.Description != "" {
		own = s.Description + "\n"
	}
	r := a.resolve(s)
	if r == nil {
		return own
	}
	if r.Description != "" {
		own += r.Description + "\n"
	}
	if r.Items != nil {
		own += a.describe(r.Items)
	}
	if r.Map != nil {
		own += a.describe(r.Map)
	}
	return own
}

func (a *openAPI) fields(s *schema) string {
	r := a.resolve(s)
	for r != nil && r.Properties == nil && (r.Items != nil || r.Map != nil) {
		if r.Items != nil {
			r = a.resolve(r.Items)
		} else {
			r = a.resolve(r.Map)
		}
	}
	if r == nil {
		return ""
	}
	var out strings.Builder
	for _, name := range sortedKeys(r.Properties) {
		p := r.Properties[name]
		out.WriteString("  " + name + "\t<" + a.typeOf(p) + ">")
		if slices.Contains(r.Required, name) {
			out.WriteString(" -required-")
		}
		if len(p.Enum) > 0 {
			shown := quoteEmpty(p.Enum)
			if len(shown) > 4 {
				shown = append(shown[:4:4], "....")
			}
			out.WriteString("\n  enum: " + strings.Join(shown, ", "))
		}
		text := p.Description
		if text == "" {
			text = "<no description>"
		}
		out.WriteString("\n" + indent(wrap(text, 76), 4) + "\n\n")
	}
	return out.String()
}

func quoteEmpty(enum []string) []string {
	out := slices.Clone(enum)
	for i, e := range out {
		if e == "" {
			out[i] = `""`
		}
	}
	return out
}

func (a *openAPI) typeOf(s *schema) string {
	switch {
	case s.Items != nil:
		return "[]" + a.typeOf(s.Items)
	case s.Map != nil:
		return "map[string]" + a.typeOf(s.Map)
	case s.Ref != "":
		if r := a.Defs[s.Ref]; r != nil && r.Type != "" && r.Type != "object" {
			return r.Type
		}
		return s.Ref[strings.LastIndex(s.Ref, ".")+1:]
	case s.Type == "object" || s.Type == "":
		return "Object"
	}
	return s.Type
}

func indent(s string, n int) string {
	pad := strings.Repeat(" ", n)
	return pad + strings.ReplaceAll(s, "\n", "\n"+pad)
}

// wrap breaks lines at spaces so that none is longer than limit, unless a
// single word is. It keeps the line breaks and the spacing of the text.
func wrap(s string, limit int) string {
	lines := strings.Split(s, "\n")
	for i, line := range lines {
		lines[i] = wrapLine(line, limit)
	}
	return strings.Join(lines, "\n")
}

func wrapLine(line string, limit int) string {
	var out strings.Builder
	width := 0
	for line != "" {
		word := strings.TrimLeft(line, " ")
		space := line[:len(line)-len(word)]
		if i := strings.IndexByte(word, ' '); i >= 0 {
			word = word[:i]
		}
		line = line[len(space)+len(word):]
		if word == "" {
			break
		}
		n := utf8.RuneCountInString(word)
		if width+len(space)+n > limit && width > 0 {
			out.WriteByte('\n')
			width, space = 0, ""
		}
		out.WriteString(space + word)
		width += len(space) + n
	}
	return out.String()
}
