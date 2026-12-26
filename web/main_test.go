package main

import (
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

const name = "REC_0002_20261223_211500.wav"

func setup(t *testing.T) (string, http.Handler) {
	t.Helper()
	dir := t.TempDir()
	for file, size := range map[string]int{
		name: headerBytes + 90*bytesPerSecond, "REC_0001.wav": 100,
		"REC_0003.wav.partial": 100, ".sequence": 1, "notes.txt": 1,
	} {
		if err := os.WriteFile(filepath.Join(dir, file), make([]byte, size), 0o644); err != nil {
			t.Fatal(err)
		}
	}
	handler, err := newServer(dir)
	if err != nil {
		t.Fatal(err)
	}
	return dir, handler
}

func do(h http.Handler, method, path string, headers ...string) *httptest.ResponseRecorder {
	r := httptest.NewRequest(method, path, nil)
	for i := 0; i < len(headers); i += 2 {
		r.Header.Set(headers[i], headers[i+1])
	}
	w := httptest.NewRecorder()
	h.ServeHTTP(w, r)
	return w
}

func TestIndexListsOnlyFinishedRecordingsNewestFirst(t *testing.T) {
	_, h := setup(t)
	body := do(h, "GET", "/").Body.String()
	for _, want := range []string{"Wed 23 Dec 2026, 21:15", "1m 30s", "Date unknown", "of recording time left"} {
		if !strings.Contains(body, want) {
			t.Errorf("page is missing %q", want)
		}
	}
	for _, unwanted := range []string{"REC_0003", "notes.txt", ".sequence"} {
		if strings.Contains(body, unwanted) {
			t.Errorf("page shows %q", unwanted)
		}
	}
	if strings.Index(body, "Recording 2") > strings.Index(body, "Recording 1") {
		t.Error("recordings are not newest first")
	}
}

func TestDownloadResumes(t *testing.T) {
	_, h := setup(t)
	w := do(h, "GET", "/recordings/"+name, "Range", "bytes=100-199")
	if w.Code != http.StatusPartialContent || w.Body.Len() != 100 {
		t.Errorf("got %d with %d bytes", w.Code, w.Body.Len())
	}
}

func TestOtherFilesAreNotServedOrDeleted(t *testing.T) {
	dir, h := setup(t)
	for _, file := range []string{"notes.txt", ".sequence", "REC_0003.wav.partial", "..%2fsecret", "REC_0009.wav"} {
		if code := do(h, "GET", "/recordings/"+file).Code; code != http.StatusNotFound {
			t.Errorf("GET %s returned %d", file, code)
		}
		if code := do(h, "POST", "/recordings/"+file+"/delete").Code; code != http.StatusNotFound {
			t.Errorf("delete %s returned %d", file, code)
		}
	}
	if entries, _ := os.ReadDir(dir); len(entries) != 5 {
		t.Errorf("%d files left, want 5", len(entries))
	}
}

func TestDelete(t *testing.T) {
	dir, h := setup(t)
	path := "/recordings/" + name + "/delete"
	if code := do(h, "GET", path).Code; code == http.StatusSeeOther {
		t.Error("GET deleted a recording")
	}
	if code := do(h, "POST", path, "Sec-Fetch-Site", "cross-site").Code; code != http.StatusForbidden {
		t.Errorf("cross-site delete returned %d", code)
	}
	if _, err := os.Stat(filepath.Join(dir, name)); err != nil {
		t.Fatal("recording was deleted by a rejected request")
	}
	if code := do(h, "POST", path, "Sec-Fetch-Site", "same-origin").Code; code != http.StatusSeeOther {
		t.Errorf("delete returned %d", code)
	}
	if _, err := os.Stat(filepath.Join(dir, name)); !os.IsNotExist(err) {
		t.Error("recording still exists")
	}
}
