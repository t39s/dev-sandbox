# Article Saver 0.1.0

Candidate 0.1.0-rc.2. Issue #24.

## Workflow

Open the source article and manually expand site-specific disclosures. Run the bookmarklet, choose the article root by CSS selector, confirm the preview and download HTML or Markdown. The suggested selector is `article` when exactly one exists and `main` otherwise. The installer generates the bookmarklet locally. The source is processed on the current page. Native details inside the selected root are included even when closed. The bookmarklet never clicks page controls. Use only material legitimately accessible to you.

## Invariants

- Preserve source order, headings, paragraphs, nested lists, tables, links, footnotes within the selected root, and native details/summary. Navigation, form contents, embedded material and explicitly hidden elements are excluded. The export can include an image's alternative text.
- HTML is the fidelity format. Markdown uses two sanitized HTML blocks and requires a viewer that supports raw HTML. Source URL and capture time accompany both formats.
- Resolve relative links against the page base. Links to included targets on the source page use local fragments. HTTP, HTTPS and mail links can open when the reader chooses them.
- Build the export from allowed HTML elements and selected attributes. Strip scripts, styles, embedded resources, forms, handlers and unsafe links. Capture initiates no remote requests and persists only through explicit download. Saved HTML has a restrictive Content Security Policy.
- Preview a sample and avoid claiming completeness. Content absent from the DOM, site-specific disclosures that are still hidden, frames, shadow DOM and footnotes outside the chosen root may be missing. Review the saved file before sharing because its source URL, links and text may contain private information.

## Acceptance

- Browser checks cover the generated bookmarklet URL, HTML and Markdown downloads, source order, Unicode, nested lists and disclosures, manually revealed text, links and their return targets, tables, cancellation and invalid input, and inert export without resource requests.
- CI, the source commit, the candidate artifact and the SHA-256 of both served files establish publication identity. The deployment copies the candidate files into the Article Saver directory of the existing site.
- On iPhone in Safari, install the bookmarklet from the candidate and open its linked sample article. Run it with the default selector and save HTML. Open the download and check that “reference” and “Back” work in the saved file, both native disclosures appear, and the unopened custom disclosure is absent. Return to the sample, expand “Custom disclosure,” run the bookmarklet again, and save Markdown. Check the second file contains “Manually revealed text.” Repeat capture on a real article with a known ending and verify the opening, ending and important links.
- Stable 0.1.0 follows owner acceptance.

## Limits

Browser policies or page CSP can block bookmarklets. Some sites need a more specific selector or manual expansion of custom disclosures. The bookmarklet does not bypass access restrictions or recover content the site has yet to load. HTML preserves text structure without reproducing the source layout.
