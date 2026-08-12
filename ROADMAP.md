# Roadmap

The project is intentionally released in small, testable steps.

## v0.1.0 — TXT to Markdown

- [x] Local TXT-to-Markdown converter.
- [x] Synthetic tests for chapters, custom patterns, GB18030, and English hard line breaks.
- [x] No external runtime dependency.

## v0.2.0 — Documentation and real-world maintenance

- [ ] Add a small, user-contributed sample that can be redistributed legally.
- [ ] Improve chapter patterns from documented issues.
- [ ] Publish a short changelog and first release.

## v0.3.0 — DOCX to Markdown

- [ ] Add DOCX conversion with a separate optional dependency group.
- [ ] Test headings, links, tables, and images using synthetic files.

## v0.4.0 — Markdown to EPUB

- [ ] Add EPUB generation and structure validation.
- [ ] Test table of contents, cover handling, and Unicode filenames.

## Later — PDF and OCR

- [ ] Add text-layer PDF conversion.
- [ ] Add OCR only as an optional dependency and document its limits.
- [ ] Keep edition-specific OCR adapters out of the default conversion path.
