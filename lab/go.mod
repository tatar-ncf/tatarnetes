module github.com/tatar-ncf/tatarnetes/lab

go 1.27.0

replace github.com/tatar-ncf/tatarnetes => ../

require (
	github.com/benhoyt/goawk v1.34.0
	github.com/tatar-ncf/tatarnetes v0.0.0-00010101000000-000000000000
	github.com/yuin/goldmark v1.8.8
	k8s.io/client-go v0.38.0
	mvdan.cc/sh/v3 v3.15.0
	sigs.k8s.io/yaml v1.6.0
)

require (
	go.yaml.in/yaml/v2 v2.4.4 // indirect
	golang.org/x/sys v0.50.0 // indirect
	golang.org/x/term v0.48.0 // indirect
)
