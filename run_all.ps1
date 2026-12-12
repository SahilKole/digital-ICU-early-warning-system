# Reproducible Run Script for ICU Risk Prediction System
# Runs all phases in order: Phase 2 (preprocessing) -> Phase 3 (evaluation) -> Tests -> Benchmarks
# Logs to reports/run_all_log.txt and stops on first failure

$ErrorActionPreference = "Stop"
$LogFile = "reports/run_all_log.txt"

function Write-Log {
    param($Message)
    $Timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    $LogMessage = "[$Timestamp] $Message"
    Write-Host $LogMessage
    Add-Content -Path $LogFile -Value $LogMessage
}

function Run-Step {
    param(
        [string]$Name,
        [string]$Command,
        [string]$Description
    )

    Write-Log "=" * 80
    Write-Log "STEP: $Name"
    Write-Log "Description: $Description"
    Write-Log "Command: $Command"
    Write-Log "=" * 80

    # Reset error action and clear last exit code
    $ErrorActionPreference = "Continue"
    $global:LASTEXITCODE = 0

    try {
        # Run command and capture output
        Invoke-Expression $Command 2>&1 | Tee-Object -Variable cmdOutput | Out-Null
        $exitCode = $LASTEXITCODE

        # Log output
        Write-Log ($cmdOutput -join "`n")

        if ($exitCode -ne 0 -and $exitCode -ne $null) {
            Write-Log "ERROR: Step failed with exit code $exitCode"
            throw "Step '$Name' failed with exit code $exitCode"
        }

        Write-Log "SUCCESS: $Name completed (exit code 0)"
        return $true
    }
    catch {
        Write-Log "FAILED: $Name - $_"
        Write-Log "Run stopped due to failure"
        return $false
    }
    finally {
        $ErrorActionPreference = "Stop"
    }
}

# Initialize log
"" | Out-File -FilePath $LogFile -Encoding utf8
Write-Log "ICU Risk Prediction System - Complete Run"
Write-Log "Start time: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')"
Write-Log ""

# Activate virtual environment
Write-Log "Activating virtual environment..."
.\venv\Scripts\Activate.ps1

# Step 1: Phase 2 - EDA and Preprocessing
$success = Run-Step `
    -Name "Phase 2: EDA and Data Quality" `
    -Command "python scripts/08_eda_report.py" `
    -Description "Generate exploratory data analysis report"

if (-not $success) { exit 1 }

# Step 2: Create sequences
$success = Run-Step `
    -Name "Phase 2: Create Sequences" `
    -Command "python scripts/07_create_sequences.py" `
    -Description "Create time-series sequences for model training"

if (-not $success) { exit 2 }

# Step 3: Phase 3 - Model Evaluation
$success = Run-Step `
    -Name "Phase 3: Model Evaluation" `
    -Command "python scripts/phase3/main.py" `
    -Description "Train and evaluate all models (XGBoost, LSTM, Attention-LSTM, Ensemble)"

if (-not $success) { exit 3 }

# Step 4: Run Tests
$success = Run-Step `
    -Name "Test Suite" `
    -Command "pytest tests/ -v --tb=short" `
    -Description "Run all unit and integration tests"

if (-not $success) { exit 4 }

# Step 5: Latency Benchmark
$success = Run-Step `
    -Name "Latency Benchmark" `
    -Command "python benchmarks/latency.py" `
    -Description "Measure end-to-end inference latency (200 iterations)"

if (-not $success) { exit 5 }

# All steps completed
Write-Log ""
Write-Log "=" * 80
Write-Log "ALL STEPS COMPLETED SUCCESSFULLY"
Write-Log "End time: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')"
Write-Log "=" * 80

exit 0
