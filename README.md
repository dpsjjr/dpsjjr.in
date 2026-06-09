# Local mirror of https://www.dpsjjr.in/

A fully self-contained, **offline** copy of the Dhilson Public School (Jhajjar)
website. Every link, image, font and stylesheet resolves locally — opening it
makes **zero network requests**.

## Run it

Either open the page directly:

```
xdg-open site/index.html      # or just double-click it
```

…or serve it over HTTP (recommended — behaves exactly like a real site):

```
./serve.sh                    # then visit http://localhost:8000/
./serve.sh 9000               # custom port
```

## What's inside

```
site/
  index.html                  # the page (server-rendered HTML + inlined CSS)
  assets/                     # localized fonts, images and stylesheets
build_mirror.py               # the script that produced site/ (re-run to refresh)
```

## How it was built

The source is a single-page Wix/Thunderbolt site. The page content is
server-side rendered and its CSS is inlined into the HTML, so `build_mirror.py`:

1. downloads the page and every referenced asset (fonts, images, CSS `url()`s);
2. rewrites all references to local relative paths;
3. bakes full-resolution photos into the Wix `<wow-image>` placeholders (the
   live site swaps these in via JavaScript);
4. converts the JavaScript-driven menu into native `#anchor` links;
5. strips the Wix runtime `<script>`s, leaving a static page that renders
   identically **without** any external calls.

To rebuild from the live site:

```
python3 build_mirror.py
```
