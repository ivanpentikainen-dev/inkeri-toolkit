# Inkeri Toolkit

Explore a family tree one branch at a time. Open a GEDCOM file, find a relative and print just their branch. The viewer runs in your browser and keeps imported files on your device.

**[Try the fictional family](https://ivanpentikainen-dev.github.io/inkeri-toolkit/)** · [Offline viewer](https://github.com/ivanpentikainen-dev/inkeri-toolkit/raw/main/Inkeri.html) · [Suomeksi](guide/fi.md) · [По-русски](guide/ru.md)

![Four generations of a fictional family in the Inkeri viewer](guide/tree.png)

## First steps

1. Open the demo and select English in the top right. Search for **Laine** and select Vilho. Use the arrow to return.
2. Choose **Open GEDCOM / JSON** to read a UTF-8 GEDCOM or an Inkeri JSON file. The largest family opens first. Choose another branch from the list or search across all branches by name or ID.
3. Select a person and choose **Edit**. Use **Save JSON** before leaving. Reopen this file to resume. Keep the original GEDCOM because notes, media and sources are outside the viewer's import subset.
4. Choose **PDF** and save as PDF in the browser print dialog. Use A3 landscape. The number beside PDF shows the sheet count for the selected branch.

<details>
<summary>See search results for Laine</summary>

![Search across the demo family](guide/search.png)

</details>

## Reading the evidence

Solid lines lead from parents to children. A dashed line indicates a partner link. GEDCOM imports require an explicit marriage event for that line. Shared parenthood alone does not establish a marriage. An absent line does not rule one out.

For projects using CSV tables, the Python tools check identifiers, dates and links. They flag potential duplicates for review without merging records. Open the exported tree.json to inspect the recorded confidence for each link, including rejected hypotheses.

    python inkeri.py example --export output
    python -m unittest -v

[CSV formats, GEDCOM limits and printing](guide/technical.md) · [Automated checks](https://github.com/ivanpentikainen-dev/inkeri-toolkit/actions/workflows/test.yml) · [MIT license](LICENSE)

## Reporting problems

[Open an issue](https://github.com/ivanpentikainen-dev/inkeri-toolkit/issues/new) with your browser, language, steps and expected result. Please use the fictional demo or invented records. Public issues are visible to everyone.
