# Bird

Bird is a terminal directory editor written in Blood. It ports the Emacs Dired workflow from [Leslie Russell’s Rust Dired](https://github.com/lesliesrussell/dired/tree/f6df192ce2eef947fa234ec7bc0bd6cd883fc7ad). It builds without Rust.

## Build and run

Use Blood 0.0.23 and Clang on macOS or Linux. The first build downloads the Blood packages pinned in `package.lock`. Git and ripgrep are used for Git status and content search respectively.

```sh
blood pkg fetch
blood build -o bird
./bird ~/Downloads
./bird --check-config
```

Pass a file path to start in its directory with point on that file. Press `?` inside Bird for key bindings, `M-x` for commands, or `C-x C-c` to quit. `C-c q` writes the active directory to the file named by `--cwd-file` or `BIRD_CWD_FILE`.

```sh
blood check
blood test
python3 tests/terminal.py
```

Build the binary before running the pseudo-terminal tests. They create and mutate temporary files under an isolated state directory.

## Everyday keys

| Keys | Action |
|---|---|
| `n` / `p`, arrows, `RET`, `^`, `g` | Move, visit, go up, and reload |
| `m`, `u`, `t`, `d` | Mark, unmark, invert marks, and flag for trash |
| `% m` / `% d` / `% u` | Mark, flag, or unmark with a regular expression |
| `% M` / `% D` / `% U` | Use a predicate such as `size>10M age>30d type=file ext=log` |
| `C`, `R`, `M`, `+`, `x` | Preview copying, moving, chmod, creating a directory, or trashing flagged entries |
| `C-x C-q`, `C-c C-c` | Edit names in Wdired and preview the renames |
| `C-x u` | Undo the last reversible operation group |
| `C-s` / `C-r` | Search forward or backward as you type. Repeat either key to move to another match. |
| `j`, `/`, `s`, `C-x M-o` | Jump to a filename, filter, change sort order, and toggle dotfiles |
| `i` / `$`, `v`, `A` | Expand or collapse a directory inline, preview a file, and search file contents |
| `!` / `&`, `O`, `w` / `W` | Run a program synchronously or with live output, choose an opener, and copy names or paths |
| `C-x 2` / `C-x 3`, `C-x o`, `C-x 0` / `C-x 1` | Split, focus another window, close this window, or keep just this window |
| `b`, `C-x k`, `J`, `C-x r m` | Switch buffers, kill a buffer, jump to a directory, and bookmark the current directory |

From an operation preview, press `x` to execute or `q` to cancel. Use `r` to change a destination, `s` to skip an entry, or `S` to skip conflicts. Use `o` or `O` to permit replacement. Bird requires typing `yes` before permanent deletion or replacement and saves replaced entries in Bird’s private recovery directory. Flagged deletion uses the macOS or freedesktop desktop trash. Set `BIRD_TRASH=private` to use Bird’s private trash for flagged deletion as well.

## Configuration and state

The default theme, `blood`, uses the [Blood website’s palette](https://blood-lang.org/) as its starting point. Choose another theme with `M-x load-theme` or set `[theme] name` in the configuration file. Bird honors `NO_COLOR`.

Bird reads `$XDG_CONFIG_HOME/bird/config.toml` or `~/.config/bird/config.toml`. Set `BIRD_CONFIG` to load another file. `DIRED_CONFIG`, `DIRED_STATE_DIR`, and `DIRED_CWD_FILE` also work as fallbacks.

```toml
[display]
show_hidden = true
sort = "name"
style = "clean"
columns = ["git", "permissions", "size", "mtime"]

[theme]
name = "nord"

[[keymap]]
key = "C-c t"
command = "dired-sort-by-time"

[[keymap]]
key = "C-c d"
exec = ["du", "-sh", "{files}"]

[[opener]]
extensions = ["txt", "md"]
command = ["vim", "+{line}", "{file}"]
terminal = true
```

The state directory holds bookmarks, prompt history, the undo journal, and Bird’s private recovery directory. It defaults to `$XDG_STATE_HOME/bird` or `~/.local/state/bird`. Set `BIRD_STATE_DIR` to choose another directory. History can be disabled with `[safety] persist_history = false`.

Directory rows arrive in batches while the terminal remains interactive. Ordering settles at the end of a scan. Inline expansion and commands that need the complete directory can wait for the scan to finish. File operation plans still run synchronously.

Bird preserves raw POSIX filename bytes for listing, file operations, opening, and synchronous program arguments. The terminal shows escaped names when bytes are invalid UTF-8. Programs given raw filenames run synchronously, and commands launched from a non-UTF-8 directory use a UTF-8 ancestor as their working directory. Some Rust Dired display options still differ.

## Website

The GitHub Pages site lives in `site/`. Preview it locally with `python3 -m http.server 8000 --directory site`.

After the repository is on GitHub, set **Settings → Pages → Source** to **GitHub Actions** and run **Deploy Bird to GitHub Pages**. The workflow deploys `site/` on changes to `main` or `master`.

## License

Dual licensed under [MIT](LICENSE-MIT) or [Apache 2.0](LICENSE-APACHE).
