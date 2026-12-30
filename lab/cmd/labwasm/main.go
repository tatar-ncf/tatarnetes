//go:build js && wasm

// Command labwasm is the browser side of the labs: it gives the page the
// functions of package course. The page runs it in a worker.
package main

import (
	"context"
	"encoding/json"
	"syscall/js"

	"github.com/tatar-ncf/tatarnetes/lab/course"
)

func main() {
	var files course.Files
	var lab *course.Lab

	export := map[string]func(args []js.Value) (any, error){
		"load": func(args []js.Value) (any, error) {
			return course.Exercises, json.Unmarshal([]byte(args[0].String()), &files)
		},
		"open": func(args []js.Value) (any, error) {
			l, err := course.Open(args[0].String(), files)
			if err != nil {
				return nil, err //nolint:wrapcheck // shown to the learner
			}
			lab = l
			return editor(lab)
		},
		"run": func(args []js.Value) (any, error) {
			w := writer{args[1]}
			return lab.Run(context.Background(), args[0].String(), w, w), nil
		},
		"complete": func(args []js.Value) (any, error) {
			return lab.Complete(context.Background(), args[0].String()), nil
		},
		"write": func(args []js.Value) (any, error) {
			lab.Write(args[0].String(), args[1].String())
			return nil, nil //nolint:nilnil // nothing to tell
		},
		"check": func([]js.Value) (any, error) { return nil, lab.Check() },
	}
	api := js.Global().Get("Object").New()
	for name, f := range export {
		api.Set(name, js.FuncOf(func(_ js.Value, args []js.Value) any { return promise(f, args) }))
	}
	js.Global().Call("labReady", api)
	select {}
}

func editor(l *course.Lab) (any, error) {
	if l.Exercise.File == "" {
		return "", nil
	}
	return l.Read(l.Exercise.File) //nolint:wrapcheck // shown to the learner
}

// writer hands terminal output to a JavaScript function.
type writer struct{ f js.Value }

func (w writer) Write(p []byte) (int, error) {
	b := js.Global().Get("Uint8Array").New(len(p))
	js.CopyBytesToJS(b, p)
	w.f.Invoke(b)
	return len(p), nil
}

// promise runs f outside of the event handler; the result goes over as JSON.
func promise(f func([]js.Value) (any, error), args []js.Value) js.Value {
	var executor js.Func
	executor = js.FuncOf(func(_ js.Value, settle []js.Value) any {
		go func() {
			defer executor.Release()
			result, err := f(args)
			if err != nil {
				settle[1].Invoke(js.Global().Get("Error").New(err.Error()))
				return
			}
			raw, err := json.Marshal(result)
			if err != nil {
				settle[1].Invoke(js.Global().Get("Error").New(err.Error()))
				return
			}
			settle[0].Invoke(js.Global().Get("JSON").Call("parse", string(raw)))
		}()
		return nil
	})
	return js.Global().Get("Promise").New(executor)
}
