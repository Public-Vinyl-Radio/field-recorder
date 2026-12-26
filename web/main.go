// Command field-recorder-web lists finished recordings for playback, download and deletion.
package main

import (
	_ "embed"
	"errors"
	"flag"
	"fmt"
	"html/template"
	"io/fs"
	"log"
	"net/http"
	"os"
	"regexp"
	"sort"
	"strconv"
	"syscall"
	"time"
)

const (
	headerBytes    = 44
	bytesPerSecond = 44100 * 4
	reserveBytes   = 200 << 20 // the recorder stops when this much space is left
)

// Unfinished recordings end in .partial, so they never match.
var recordingName = regexp.MustCompile(`^REC_(\d{4,})(?:_(\d{8}_\d{6}))?\.wav$`)

//go:embed index.html
var indexHTML string

var indexPage = template.Must(template.New("index").Parse(indexHTML))

type recording struct {
	Name, Title, Date, Length, Size string
	sequence                        int
}

type server struct {
	root *os.Root // confines every file operation to the recordings directory
	dir  string
}

func newServer(dir string) (http.Handler, error) {
	root, err := os.OpenRoot(dir)
	if err != nil {
		return nil, err
	}
	s := &server{root: root, dir: dir}
	mux := http.NewServeMux()
	mux.HandleFunc("GET /{$}", s.index)
	mux.HandleFunc("GET /recordings/{name}", s.download)
	mux.HandleFunc("POST /recordings/{name}/delete", s.delete)
	// There is no login, so stop other websites from submitting the delete form.
	return http.NewCrossOriginProtection().Handler(mux), nil
}

func (s *server) index(w http.ResponseWriter, r *http.Request) {
	recordings, err := s.list()
	if err != nil {
		fail(w, err)
		return
	}
	page := struct {
		Recordings []recording
		Remaining  string
	}{Recordings: recordings}
	var disk syscall.Statfs_t
	if err := syscall.Statfs(s.dir, &disk); err == nil {
		free := max(0, int64(disk.Bavail)*int64(disk.Bsize)-reserveBytes)
		page.Remaining = duration(free / bytesPerSecond)
	}
	w.Header().Set("Content-Type", "text/html; charset=utf-8")
	w.Header().Set("Cache-Control", "no-store")
	if err := indexPage.Execute(w, page); err != nil {
		log.Print(err)
	}
}

func (s *server) list() ([]recording, error) {
	entries, err := fs.ReadDir(s.root.FS(), ".")
	if err != nil {
		return nil, err
	}
	var recordings []recording
	for _, entry := range entries {
		match := recordingName.FindStringSubmatch(entry.Name())
		if match == nil || !entry.Type().IsRegular() {
			continue
		}
		info, err := entry.Info()
		if errors.Is(err, fs.ErrNotExist) {
			continue // deleted since the directory was read
		} else if err != nil {
			return nil, err
		}
		sequence, err := strconv.Atoi(match[1])
		if err != nil {
			continue
		}
		date := "Date unknown"
		if t, err := time.Parse("20060102_150405", match[2]); err == nil {
			date = t.Format("Mon 2 Jan 2006, 15:04")
		}
		recordings = append(recordings, recording{
			Name:     entry.Name(),
			Title:    "Recording " + strconv.Itoa(sequence),
			Date:     date,
			Length:   duration(max(0, info.Size()-headerBytes) / bytesPerSecond),
			Size:     fmt.Sprintf("%.1f MB", float64(info.Size())/1e6),
			sequence: sequence,
		})
	}
	sort.Slice(recordings, func(i, j int) bool {
		return recordings[i].sequence > recordings[j].sequence
	})
	return recordings, nil
}

func (s *server) download(w http.ResponseWriter, r *http.Request) {
	name := r.PathValue("name")
	if !recordingName.MatchString(name) {
		http.NotFound(w, r)
		return
	}
	file, err := s.root.Open(name)
	if err != nil {
		fail(w, err)
		return
	}
	defer file.Close()
	info, err := file.Stat()
	if err != nil {
		fail(w, err)
		return
	}
	w.Header().Set("Content-Type", "audio/wav")
	// ServeContent handles range requests, so downloads can resume and players can seek.
	http.ServeContent(w, r, name, info.ModTime(), file)
}

func (s *server) delete(w http.ResponseWriter, r *http.Request) {
	name := r.PathValue("name")
	if !recordingName.MatchString(name) {
		http.NotFound(w, r)
		return
	}
	if err := s.root.Remove(name); err != nil {
		fail(w, err)
		return
	}
	log.Printf("Deleted %s", name)
	http.Redirect(w, r, "/", http.StatusSeeOther)
}

func fail(w http.ResponseWriter, err error) {
	if errors.Is(err, fs.ErrNotExist) {
		http.Error(w, "Recording not found", http.StatusNotFound)
		return
	}
	log.Print(err)
	http.Error(w, "Something went wrong", http.StatusInternalServerError)
}

func duration(seconds int64) string {
	if seconds >= 3600 {
		return fmt.Sprintf("%dh %02dm", seconds/3600, seconds/60%60)
	}
	return fmt.Sprintf("%dm %02ds", seconds/60, seconds%60)
}

func main() {
	dir := flag.String("dir", "/srv/recordings", "recordings directory")
	address := flag.String("listen", ":80", "address to listen on")
	flag.Parse()

	handler, err := newServer(*dir)
	if err != nil {
		log.Fatal(err)
	}
	// No write timeout: a long recording can take many minutes to download.
	server := &http.Server{
		Addr: *address, Handler: handler,
		ReadHeaderTimeout: 10 * time.Second, IdleTimeout: 2 * time.Minute,
	}
	log.Fatal(server.ListenAndServe())
}
