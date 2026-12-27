# Reproduce or audit the study

## Fast offline audit

Extract the repository to a short, fresh path. In its root run `python -B verify.py` with Python 3.12 or 3.13 and NumPy. Python assertions must be enabled. No downloads are needed when NumPy is present. This verifies the release manifest, checks the registered output fingerprints, and recomputes the exploratory tables on the saved evidence and group weights. It also checks all paired atlas labels and the stored upstream scores. It runs without a corpus, fitted model, external service or network call. Use `python -B verify.py --full` to additionally replay the original numerical audit of ranks, probabilities, attribution, official scores and registered intervals.

## Reproduce just the post-protocol supplement

The extension is [documented separately](../exploratory/README.md). From the unmodified root these commands are read-only except for optional browser screenshots. Use Python with NumPy and, for independent checking, R with jsonlite. R 4.3.3 and jsonlite 2.0.0 were used.

```powershell
python -B code/08_recalibration.py --check
Rscript --vanilla code/check_recalibration.R
python -B code/check_editions.py
```

The edition check requires the report environment. To regenerate in a disposable copy, run 08 without --check, then 09 with the scientific environment and 10 with the report environment. Run `python -B code/06_atlas.py --reuse-claims` to rebuild the atlas from the licensed claim text in the included offline page. No training or embedding pass is needed. The R audit and release checks use the original corpus-free exports. For an optional direct check against the pinned scorer, obtain the two source files and upstream modules described below (corpus.jsonl, claims_dev.jsonl, data.py and metrics.py), then run the recalibration scorer wrapper with --check.

## Full workflow

Use a disposable copy of the repository. Rebuilding outputs changes timing files and may change numeric roundoff or graphics. Keep the submitted copy intact for hash checks. Work from the root. The existing Windows run used a scientific Python 3.13.17 environment, an isolated CPU encoder environment with the same Python and a Python 3.12.14 report environment. The requirements files capture the versions used. They are environment records rather than a portability guarantee. Use existing equivalents or install dependencies in your own isolated environments if permitted. Browser QA used Node 24.24.0, Playwright 1.62.1 and local Chrome. It is optional for analytical reproduction.

The commands below use PowerShell. Environment variables apply to that shell. Use an empty private directory for a fresh build. Allow room for the original archive, unreleased local source data, the model, SQLite, caches and environments. Do not commit those files.

```powershell
New-Item -ItemType Directory -Force private/source,private/model,private/index,private/logs,private/scorer | Out-Null
$env:PYTHONUTF8='1'
$env:PYTHONDONTWRITEBYTECODE='1'
$env:OPENBLAS_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
$env:BLIS_NUM_THREADS='1'
$env:NUMEXPR_NUM_THREADS='1'
$env:MPLBACKEND='Agg'
$env:MPLCONFIGDIR=Join-Path (Get-Location) 'private/.mpl'
py -3.13 -m venv private/main
py -3.13 -m venv private/nlp
py -3.12 -m venv private/layout
$p='private/main/Scripts/python.exe'
$n='private/nlp/Scripts/python.exe'
$q='private/layout/Scripts/python.exe'
& $p -m pip install -r code/requirements-analysis.txt
& $n -m pip install -r code/requirements-encoder.txt
& $q -m pip install -r code/requirements-report.txt
```

### Obtain and check the sources

Read [Sources](Sources.md) first. Download the official data archive unchanged. If its digest differs, stop and locate the exact archived release. Never replace the registered fingerprint with the new value. No access token is necessary for this workflow. No hidden labels or submissions are requested.

```powershell
curl.exe -fSL --proto '=https' --proto-redir '=https' -o private/source/data.tar.gz 'https://scifact.s3-us-west-2.amazonaws.com/release/latest/data.tar.gz'
Get-FileHash private/source/data.tar.gz
$meta=Get-Content evidence/model.json -Raw | ConvertFrom-Json
foreach ($file in $meta.files) {
    $url='https://huggingface.co/'+$meta.id+'/resolve/'+$meta.revision+'/'+$file.file
    $path=Join-Path 'private/model' (Split-Path $file.file -Leaf)
    curl.exe -fSL --proto '=https' --proto-redir '=https' -o $path $url
    if ($LASTEXITCODE -ne 0 -or (Get-FileHash $path).Hash -ne $file.sha256) {throw 'Model artifact mismatch'}
}
```

### Build in order

Check the exit of each step before continuing. No cross-validation file, test label, large text collection, hosted model or external API is used. Expect many minutes of CPU inference. The manuscript is an edition specific to this release. Do not repurpose its narrative for another dataset.

```powershell
& $p code/00_intake.py
& $n code/01_embed.py
& $p code/02_retrieval.py
& $q code/check_source.py --scores
& $p code/features.py
& $p code/03_models.py
& $p code/04_evaluate.py
& $p code/check_linear.py
& $p code/05_figures.py
& $q code/06_atlas.py
& $q code/07_manuscript.py
& $q code/08_recalibration.py
& $p code/09_transitions.py
& $q code/10_supplement.py
& $q code/check_editions.py
```

The intake creates the schema in [schema.sql](../code/schema.sql). It expects no existing study database. A single optional lexical pass (`02_retrieval.py --lexical` after the embedding file has been initialized) allowed CPU overlap on the study workstation. Normal sequential execution yields the same feature definitions. The encoder saves flushed vectors by source order and restarts with valid normalized batches in the same work directory. Retrieval writes one checkpoint per method and the learner writes one per training fold. Resume only for unchanged data, software, plan and code. Use a new work directory after changes. Roundoff, low-rank decompositions and ties near floating-point resolution can vary across BLAS, hardware or package versions.

[The coefficient check](../code/check_linear.py) moves the exported intercepts and coefficients onto unscaled features and recomputes final margins across all evaluation and diagnostic pairs. It reuses the private feature cache. The registered digest refers to the submitted Windows design file, including line endings. Rebuild the upstream score table without --check if required. After a rebuild, compare data objects, numeric tables and intervals with the unmodified extract. Timings, file hashes of regenerated results and embedded report metadata may differ. Use `verify.py` on the original release for the exact integrity check. To apply it to regenerated tables, run `verify.py --full` in a disposable copy without the release manifest and retain the original registration and byte-identical design. The verifier does not update a manifest.

### Independent checks

[Raw reconstruction](../code/check_source.py) compares the validated archive directly with SQLite and recomputes two lexical scores using Python counters for every 60th sorted development claim starting at the first. [Offline reconstruction](../verify.py) uses a separate implementation from the estimators. To execute the original AllenAI scorer locally, obtain the two unmodified files at the stated revision and review them before running. The wrapper checks their Git blob IDs. It writes an official-format file only inside private storage.

```powershell
$base='https://raw.githubusercontent.com/allenai/scifact/68b98a56d93e0f9da0d2aab4e6c3294699a0f72e/verisci/evaluate/lib/'
foreach ($file in @('data.py','metrics.py')) {
    curl.exe -fSL --proto '=https' --proto-redir '=https' -o (Join-Path 'private/scorer' $file) ($base+$file)
}
& $p code/check_official.py
& $p code/check_recalibration_scorer.py --check
node code/check_browser.cjs --report
```

For browser checks, create a local private folder for screenshots. Playwright must be available in the Node module search path. Local QA runs disconnected browser contexts and writes screenshots under private. Open [the atlas](../explorer/index.html) with a local browser directly. GitHub source preview does not execute a standalone HTML application. See the [manual review](Inspection.md) for the short inspection path.
