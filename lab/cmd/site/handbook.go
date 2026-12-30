package main

import (
	"bytes"
	_ "embed"
	"fmt"
	"html/template"
	"net/url"
	"os"
	"path"
	"path/filepath"
	"regexp"
	"strings"
	"unicode"

	"github.com/yuin/goldmark"
	"github.com/yuin/goldmark/ast"
	"github.com/yuin/goldmark/extension"
	"github.com/yuin/goldmark/parser"
	"github.com/yuin/goldmark/renderer/html"
	"github.com/yuin/goldmark/text"
	"github.com/yuin/goldmark/util"
)

const (
	repository = "https://github.com/tatar-ncf/tatarnetes/blob/main/"
	indexPage  = "index.html"
	// The headings of the two halves of a bilingual file.
	english = "English"
	tatar   = "Татарча"
)

// chapter is a page of the handbook. The text stays where it is maintained; a
// chapter only names the file and, when the file speaks two languages, the
// section.
type chapter struct {
	Page, Title, Lang string
	source, section   string
}

var chapters = []chapter{
	{indexPage, "Tatarnetes", "en", "README.md", english},
	{"install.html", "Install", "en", "INSTALL.md", ""},
	{"cozystack.html", "The Cozystack catalog", "en", "marketplace/README.md", ""},
	{"commands.html", "Command dictionary", "en", "docs/commands.md", ""},
	{"terminology.html", "Glossary", "en", "docs/terminology.tt.md", ""},
	{"architecture.html", "Architecture", "en", "docs/architecture.md", english},
	{"kullama.html", "Kullama", "en", "kullama/README.md", english},
	{"tt.html", "Татарнетес", "tt", "README.md", tatar},
	{"tt-architecture.html", "Архитектура", "tt", "docs/architecture.md", tatar},
	{"tt-kullama.html", "Куллама", "tt", "kullama/README.md", tatar},
	{"ru-cozystack.html", "Установка в Cozystack", "ru", "marketplace/README.ru.md", ""},
}

//go:embed page.html
var pageHTML string

var page = template.Must(template.New("page").Parse(pageHTML))

type pageData struct {
	chapter
	Chapters []chapter
	Body     template.HTML
}

func handbook(root, out string) error {
	for _, c := range chapters {
		raw, err := os.ReadFile(filepath.Join(root, filepath.FromSlash(c.source)))
		if err != nil {
			return fmt.Errorf("handbook: %w", err)
		}
		md := string(raw)
		if c.section != "" {
			if md, err = section(md, c.section); err != nil {
				return fmt.Errorf("%s: %w", c.source, err)
			}
			md = "# " + c.Title + "\n" + md
		}
		body, images, err := render(c, md)
		if err != nil {
			return fmt.Errorf("%s: %w", c.source, err)
		}
		for _, img := range images {
			if err := copyFile(filepath.Join(root, filepath.FromSlash(img)), filepath.Join(out, "media", path.Base(img))); err != nil {
				return fmt.Errorf("%s: %w", c.source, err)
			}
		}
		var rendered bytes.Buffer
		if err := page.Execute(&rendered, pageData{c, chapters, template.HTML(body)}); err != nil { //nolint:gosec // our own Markdown
			return fmt.Errorf("%s: %w", c.Page, err)
		}
		if err := write(filepath.Join(out, c.Page), rendered.Bytes()); err != nil {
			return err
		}
	}
	return nil
}

// rawImage finds the images of the repository in the HTML; Markdown ones look
// the same there.
var rawImage = regexp.MustCompile(`<img src="([^":]+)"`)

// render turns a chapter into HTML and returns the images it shows, by path
// from the root of the repository.
func render(c chapter, md string) (body string, images []string, err error) {
	gm := goldmark.New(
		goldmark.WithExtensions(extension.GFM),
		goldmark.WithParserOptions(parser.WithAutoHeadingID()),
		goldmark.WithRendererOptions(html.WithUnsafe()), // the repository's own HTML: images
	)
	src := []byte(md)
	doc := gm.Parser().Parse(text.NewReader(src), parser.WithContext(parser.NewContext(parser.WithIDs(&headingIDs{seen: map[string]int{}}))))
	image := func(dest string) string {
		full := path.Join(path.Dir(c.source), dest)
		images = append(images, full)
		return "media/" + path.Base(full)
	}
	err = ast.Walk(doc, func(n ast.Node, entering bool) (ast.WalkStatus, error) {
		if !entering {
			return ast.WalkContinue, nil
		}
		switch n := n.(type) {
		case *ast.Link:
			n.Destination = []byte(link(c, string(n.Destination)))
		case *ast.Heading:
			if c.section != "" && n.Level > 2 { // the section's own heading became the page's title
				n.Level--
			}
		}
		return ast.WalkContinue, nil
	})
	if err != nil {
		return "", nil, fmt.Errorf("links: %w", err)
	}
	var out bytes.Buffer
	if err := gm.Renderer().Render(&out, src, doc); err != nil {
		return "", nil, fmt.Errorf("render: %w", err)
	}
	body = rawImage.ReplaceAllStringFunc(out.String(), func(tag string) string {
		return `<img src="` + image(rawImage.FindStringSubmatch(tag)[1]) + `"`
	})
	return body, images, nil
}

// link sends a link between files of the repository to the handbook's page of
// that file, or to the file on GitHub.
func link(c chapter, dest string) string {
	if strings.Contains(dest, "://") || strings.HasPrefix(dest, "#") || strings.HasPrefix(dest, "mailto:") {
		return dest
	}
	file, anchor, _ := strings.Cut(dest, "#")
	file = path.Join(path.Dir(c.source), file)
	if anchor != "" {
		anchor = "#" + anchor
	}
	var found string
	for _, other := range chapters {
		if other.source == file && (found == "" || other.Lang == c.Lang) && (found == "" || c.Lang != "en") {
			found = other.Page
		}
	}
	if found != "" {
		return found + anchor
	}
	return repository + (&url.URL{Path: file}).EscapedPath() + anchor
}

// headingIDs makes the anchors GitHub makes, for any alphabet.
type headingIDs struct{ seen map[string]int }

func (h *headingIDs) Generate(value []byte, _ ast.NodeKind) []byte {
	var out strings.Builder
	for _, r := range strings.ToLower(string(value)) {
		switch {
		case unicode.IsLetter(r) || unicode.IsNumber(r) || r == '-' || r == '_':
			out.WriteRune(r)
		case r == ' ':
			out.WriteByte('-')
		}
	}
	id := out.String()
	n := h.seen[id]
	h.seen[id]++
	if n > 0 {
		id = fmt.Sprintf("%s-%d", id, n)
	}
	return []byte(id)
}

func (h *headingIDs) Put(value []byte) { h.seen[util.BytesToReadOnlyString(value)]++ }
