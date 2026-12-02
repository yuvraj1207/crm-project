param(
    [Parameter(Position = 0)]
    [ValidateSet("install", "seed", "run", "reconcile", "test", "demo")]
    [string]$Task = "test"
)

$ErrorActionPreference = "Stop"

switch ($Task) {
    "install" {
        py -3.12 -m venv .venv
        .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    }
    "seed" {
        .\.venv\Scripts\python.exe -m scripts.seed
    }
    "run" {
        .\.venv\Scripts\uvicorn.exe app.main:app --reload
    }
    "reconcile" {
        .\.venv\Scripts\python.exe -m scripts.reconcile
    }
    "test" {
        .\.venv\Scripts\pytest.exe -v
    }
    "demo" {
        .\.venv\Scripts\python.exe -m scripts.seed
        .\.venv\Scripts\python.exe -m scripts.reconcile
        .\.venv\Scripts\pytest.exe -v
    }
}
