package cluster

import (
	"os"
	"strings"
	"testing"
)

// testdata/explain-*.txt is what kubectl 1.38 printed for a 1.38 cluster:
//
//	while read -r p; do kubectl explain "$p" > "explain-$p.txt"; done < explain-paths.txt
func TestExplainAsKubectl(t *testing.T) {
	paths, err := os.ReadFile("testdata/explain-paths.txt")
	if err != nil {
		t.Fatal(err)
	}
	api, err := loadSchema()
	if err != nil {
		t.Fatal(err)
	}
	for p := range strings.FieldsSeq(string(paths)) {
		want, err := os.ReadFile("testdata/explain-" + p + ".txt")
		if err != nil {
			t.Fatal(err)
		}
		got, err := api.explain(p)
		if err != nil {
			t.Errorf("%s: %v", p, err)
			continue
		}
		g, w := strings.Split(got, "\n"), strings.Split(string(want), "\n")
		for i := range max(len(g), len(w)) {
			if i >= len(g) || i >= len(w) || g[i] != w[i] {
				t.Errorf("%s differs at line %d\n got %q\nwant %q", p, i+1, at(g, i), at(w, i))
				break
			}
		}
	}
	for p, want := range map[string]string{
		"deployments.spec.zzz": `field "zzz" does not exist`, "nosuch": `the server doesn't have a resource type "nosuch"`,
	} {
		if _, err := api.explain(p); err == nil || err.Error() != want {
			t.Errorf("%s: %v, want %s", p, err, want)
		}
	}
}

func at(lines []string, i int) string {
	if i < len(lines) {
		return lines[i]
	}
	return "(end)"
}
