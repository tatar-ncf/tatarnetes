// Command site builds the static site of the project: the handbook, rendered
// from the README and docs, and the browser labs. GitHub Pages and the
// Cozystack applications serve the same files.
//
//	GOOS=js GOARCH=wasm go build -o lab.wasm ./cmd/labwasm
//	go run ./cmd/site -root .. -wasm lab.wasm -runtime "$(go env GOROOT)/lib/wasm/wasm_exec.js" -out ../_site
package main

import (
	"encoding/json"
	"flag"
	"fmt"
	"io/fs"
	"log"
	"os"
	"path/filepath"
	"strings"
)

// project is what the labs run: the scripts of ayda with their data.
var project = []string{"bin", "lib", "data", "locale", "kullama"}

func main() {
	root := flag.String("root", "..", "the root of the repository")
	out := flag.String("out", "../_site", "the directory to write")
	wasm := flag.String("wasm", "lab.wasm", "the labs, built from ./cmd/labwasm")
	runtime := flag.String("runtime", "", "wasm_exec.js of the Go toolchain that built them")
	flag.Parse()
	if err := build(*root, *out, *wasm, *runtime); err != nil {
		log.Fatal(err)
	}
}

func build(root, out, wasm, runtime string) error {
	if err := handbook(root, filepath.Join(out, "handbook")); err != nil {
		return err
	}
	files, err := pack(root, project)
	if err != nil {
		return err
	}
	packed, err := json.Marshal(files)
	if err != nil {
		return fmt.Errorf("project files: %w", err)
	}
	if err := write(filepath.Join(out, "labs", "project.json"), packed); err != nil {
		return err
	}
	web := filepath.Join(root, "lab", "web")
	copies := map[string]string{
		filepath.Join(web, indexPage): indexPage, filepath.Join(web, "site.css"): "site.css",
		filepath.Join(root, "brand", "tatarnetes-logo.svg"): "logo.svg",
		wasm: "labs/lab.wasm", runtime: "labs/wasm_exec.js",
	}
	for _, name := range []string{indexPage, "lab.css", "lab.js", "worker.js"} {
		copies[filepath.Join(web, "labs", name)] = "labs/" + name
	}
	for from, to := range copies {
		if err := copyFile(from, filepath.Join(out, filepath.FromSlash(to))); err != nil {
			return err
		}
	}
	return nil
}

// pack reads the text files of some directories, by path from the root.
func pack(root string, dirs []string) (map[string]string, error) {
	files := map[string]string{}
	for _, dir := range dirs {
		err := filepath.WalkDir(filepath.Join(root, dir), func(p string, d fs.DirEntry, err error) error {
			if err != nil || d.IsDir() {
				return err
			}
			raw, err := os.ReadFile(p) //nolint:gosec // the repository's own files
			if err != nil {
				return err //nolint:wrapcheck // wrapped below
			}
			rel, err := filepath.Rel(root, p)
			files[filepath.ToSlash(rel)] = string(raw)
			return err //nolint:wrapcheck // wrapped below
		})
		if err != nil {
			return nil, fmt.Errorf("pack %s: %w", dir, err)
		}
	}
	return files, nil
}

func write(name string, data []byte) error {
	if err := os.MkdirAll(filepath.Dir(name), 0o755); err != nil { //nolint:gosec // a public site
		return fmt.Errorf("write: %w", err)
	}
	if err := os.WriteFile(name, data, 0o644); err != nil { //nolint:gosec // a public site
		return fmt.Errorf("write: %w", err)
	}
	return nil
}

func copyFile(from, to string) error {
	data, err := os.ReadFile(from)
	if err != nil {
		return fmt.Errorf("copy: %w", err)
	}
	return write(to, data)
}

// section cuts a second-level section out of a Markdown file, heading included.
func section(text, heading string) (string, error) {
	_, rest, ok := strings.Cut("\n"+text, "\n## "+heading+"\n")
	if !ok {
		return "", fmt.Errorf("no section %q", heading)
	}
	inCode := false
	var out []string
	for line := range strings.SplitSeq(rest, "\n") {
		if strings.HasPrefix(line, "```") {
			inCode = !inCode
		}
		if !inCode && strings.HasPrefix(line, "## ") {
			break
		}
		out = append(out, line)
	}
	return strings.Join(out, "\n"), nil
}
