package shell

import (
	"bytes"
	"io"
	"io/fs"
	"path"
	"sort"
	"strings"
	"sync"
	"time"
)

// FS is the small in-memory file system the scripts run on: the project's own
// files under one directory, the learner's manifests, /tmp and /dev/null.
type FS struct {
	mu    sync.Mutex // the parts of a pipeline run at the same time
	files map[string]*file
	now   func() time.Time
}

type file struct {
	name string
	data []byte
	mode fs.FileMode
	mod  time.Time
}

// NewFS returns a file system that has only / and /dev/null.
func NewFS(now func() time.Time) *FS {
	f := &FS{files: map[string]*file{}, now: now}
	f.MkdirAll("/tmp")
	f.Write("/dev/null", nil, 0o666|fs.ModeDevice)
	return f
}

// MkdirAll creates a directory and its parents.
func (f *FS) MkdirAll(name string) {
	f.mu.Lock()
	defer f.mu.Unlock()
	f.mkdir(path.Clean("/" + name))
}

func (f *FS) mkdir(name string) {
	if _, ok := f.files[name]; !ok {
		f.files[name] = &file{name: name, mode: fs.ModeDir | 0o755, mod: f.now()}
	}
	if name != "/" {
		f.mkdir(path.Dir(name))
	}
}

// Write stores a file, creating the directories above it.
func (f *FS) Write(name string, data []byte, mode fs.FileMode) {
	f.mu.Lock()
	defer f.mu.Unlock()
	name = path.Clean("/" + name)
	f.mkdir(path.Dir(name))
	f.files[name] = &file{name: name, data: data, mode: mode, mod: f.now()}
}

// Read returns the content of a file.
func (f *FS) Read(name string) ([]byte, error) {
	n, err := f.lookup("open", name)
	if err != nil {
		return nil, err
	}
	f.mu.Lock()
	defer f.mu.Unlock()
	return n.data, nil
}

// Remove deletes a file or a whole directory.
func (f *FS) Remove(name string) {
	f.mu.Lock()
	defer f.mu.Unlock()
	name = path.Clean("/" + name)
	for p := range f.files {
		if p == name || strings.HasPrefix(p, name+"/") {
			delete(f.files, p)
		}
	}
}

// List returns the entries of a directory, sorted by name.
func (f *FS) List(name string) ([]fs.DirEntry, error) {
	dir, err := f.lookup("open", name)
	if err != nil {
		return nil, err
	}
	f.mu.Lock()
	defer f.mu.Unlock()
	var out []fs.DirEntry
	for p, n := range f.files {
		if p != "/" && path.Dir(p) == dir.name {
			out = append(out, fs.FileInfoToDirEntry(n))
		}
	}
	sort.Slice(out, func(i, j int) bool { return out[i].Name() < out[j].Name() })
	return out, nil
}

// Stat describes a file.
func (f *FS) Stat(name string) (fs.FileInfo, error) {
	n, err := f.lookup("stat", name)
	if err != nil {
		return nil, err
	}
	return n, nil
}

func (f *FS) lookup(op, name string) (*file, error) {
	f.mu.Lock()
	defer f.mu.Unlock()
	name = path.Clean("/" + name)
	if n, ok := f.files[name]; ok {
		return n, nil
	}
	return nil, &fs.PathError{Op: op, Path: name, Err: fs.ErrNotExist}
}

// reader and writer are the two ways the shell opens a file.
type reader struct{ *bytes.Reader }

func (reader) Write([]byte) (int, error) { return 0, fs.ErrPermission }
func (reader) Close() error              { return nil }

type writer struct {
	fs   *FS
	name string
}

func (writer) Read([]byte) (int, error) { return 0, io.EOF }
func (writer) Close() error             { return nil }

func (w writer) Write(p []byte) (int, error) {
	n, err := w.fs.lookup("write", w.name)
	if err != nil {
		return 0, err
	}
	w.fs.mu.Lock()
	defer w.fs.mu.Unlock()
	if n.mode&fs.ModeDevice == 0 {
		n.data = append(n.data, p...)
	}
	return len(p), nil
}

// open serves a redirection: reading, truncating or appending.
//
//nolint:revive // flag-parameter: the two of open(2) that matter here
func (f *FS) open(name string, write, truncate bool) (io.ReadWriteCloser, error) {
	if !write {
		n, err := f.lookup("open", name)
		if err != nil {
			return nil, err
		}
		f.mu.Lock()
		defer f.mu.Unlock()
		return reader{bytes.NewReader(n.data)}, nil
	}
	n, err := f.lookup("open", name)
	switch {
	case err != nil:
		if _, err := f.lookup("open", path.Dir(path.Clean("/"+name))); err != nil {
			return nil, err
		}
		f.Write(name, nil, 0o644)
	case n.IsDir():
		return nil, &fs.PathError{Op: "open", Path: name, Err: fs.ErrInvalid}
	case truncate:
		f.mu.Lock()
		defer f.mu.Unlock()
		n.data = nil
	}
	return writer{f, name}, nil
}

// file is its own fs.FileInfo.

func (n *file) Name() string       { return path.Base(n.name) }
func (n *file) Size() int64        { return int64(len(n.data)) }
func (n *file) Mode() fs.FileMode  { return n.mode }
func (n *file) ModTime() time.Time { return n.mod }
func (n *file) IsDir() bool        { return n.mode.IsDir() }
func (n *file) Sys() any           { return nil }
