package main

import (
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func TestSection(t *testing.T) {
	md := "# T\n## One\na\n```\n## not a heading\n```\n### Sub\n## Two\nb\n"
	got, err := section(md, "One")
	if err != nil || got != "a\n```\n## not a heading\n```\n### Sub" {
		t.Errorf("section One = %q, %v", got, err)
	}
	if _, err := section(md, "Three"); err == nil {
		t.Error("a missing section is no error")
	}
}

func TestLink(t *testing.T) {
	readme, kullama := chapters[0], chapters[5]
	for _, c := range []struct {
		from       chapter
		dest, want string
	}{
		{readme, "docs/commands.md", "commands.html"},
		{readme, "docs/terminology.tt.md#x", "terminology.html#x"},
		{readme, "#install", "#install"},
		{readme, "https://example.org/a", "https://example.org/a"},
		{readme, "lib/teatime.sh", repository + "lib/teatime.sh"},
		{kullama, "recipe.yaml", repository + "kullama/recipe.yaml"},
		{kullama, "../README.md", "index.html"},
		{chapters[6], "docs/architecture.md", "tt-architecture.html"},
	} {
		if got := link(c.from, c.dest); got != c.want {
			t.Errorf("link(%s, %s) = %s, want %s", c.from.Page, c.dest, got, c.want)
		}
	}
}

func TestHandbook(t *testing.T) {
	out := t.TempDir()
	if err := handbook("../../..", out); err != nil {
		t.Fatal(err)
	}
	for _, c := range chapters {
		html, err := os.ReadFile(filepath.Join(out, c.Page))
		if err != nil {
			t.Fatal(err)
		}
		if n := strings.Count(string(html), "<h1"); n != 1 {
			t.Errorf("%s has %d first-level headings", c.Page, n)
		}
	}
}
