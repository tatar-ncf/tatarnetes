# The browser labs and the handbook.
#
#   make test   the shell, the simulated cluster and every answer of the course
#   make site   the static site in ../_site
#   make e2e    the labs in a headless browser, right answers and wrong ones

GO ?= go
OUT ?= ../_site

.PHONY: site test e2e

site:
	GOOS=js GOARCH=wasm $(GO) build -trimpath -ldflags='-s -w' -o lab.wasm ./cmd/labwasm
	$(GO) run ./cmd/site -root .. -wasm lab.wasm -runtime "$$($(GO) env GOROOT)/lib/wasm/wasm_exec.js" -out $(OUT)

test:
	$(GO) vet ./...
	$(GO) test ./...

e2e: site
	cd e2e && npm ci && npx playwright test
