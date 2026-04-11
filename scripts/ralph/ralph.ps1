param(
    [string]$Tool = "trae",
    [int]$MaxIterations = 10
)

if ($Tool -notin @("amp", "claude", "trae")) {
    Write-Host "Error: Invalid tool '$Tool'. Must be 'amp', 'claude', or 'trae'." -ForegroundColor Red
    exit 1
}

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectRoot = Split-Path -Parent (Split-Path -Parent $ScriptDir)
$PrdFile = Join-Path $ScriptDir "prd.json"
$ProgressFile = Join-Path $ScriptDir "progress.txt"
$ArchiveDir = Join-Path $ScriptDir "archive"
$LastBranchFile = Join-Path $ScriptDir ".last-branch"
$TraePromptFile = Join-Path $ScriptDir "trae-prompt.md"

function Get-BranchName {
    param([string]$FilePath)
    if (-not (Test-Path $FilePath)) { return "" }
    try {
        $json = Get-Content $FilePath -Raw | ConvertFrom-Json
        if ($json.branchName) { return $json.branchName }
        return ""
    } catch {
        return ""
    }
}

function Get-NextStory {
    if (-not (Test-Path $PrdFile)) { return $null }
    try {
        $json = Get-Content $PrdFile -Raw | ConvertFrom-Json
        $sorted = $json.userStories | Sort-Object priority
        foreach ($story in $sorted) {
            if ($story.passes -eq $false) { return $story }
        }
        return $null
    } catch {
        return $null
    }
}

function Get-CompletedCount {
    if (-not (Test-Path $PrdFile)) { return 0 }
    try {
        $json = Get-Content $PrdFile -Raw | ConvertFrom-Json
        $completed = ($json.userStories | Where-Object { $_.passes -eq $true }).Count
        return $completed
    } catch {
        return 0
    }
}

function Get-TotalCount {
    if (-not (Test-Path $PrdFile)) { return 0 }
    try {
        $json = Get-Content $PrdFile -Raw | ConvertFrom-Json
        return $json.userStories.Count
    } catch {
        return 0
    }
}

function Write-TraePrompt {
    param($Story, $PrdJson)
    $criteriaBlock = ""
    foreach ($c in $Story.acceptanceCriteria) {
        $criteriaBlock += "- [ ] $c`n"
    }
    $prompt = @"
# Ralph Task: $($Story.id) - $($Story.title)

## Project
$($PrdJson.project): $($PrdJson.description)

## Current Story
**ID:** $($Story.id)
**Title:** $($Story.title)
**Priority:** $($Story.priority)
**Description:** $($Story.description)

## Acceptance Criteria
$criteriaBlock

## Instructions
1. Read the PRD at ``prd.json`` and the progress log at ``progress.txt``
2. Implement the above story completely
3. Run quality checks (typecheck, lint, tests)
4. If all checks pass, update ``prd.json`` to set ``passes: true`` for story $($Story.id)
5. Append your progress to ``progress.txt``
6. Update AGENTS.md if you discover reusable patterns

## Important
- Work on ONLY this one story
- Follow existing code patterns in the project
- Do NOT commit broken code
- Keep changes focused and minimal
"@
    $prompt | Out-File $TraePromptFile -Encoding utf8
}

if ((Test-Path $PrdFile) -and (Test-Path $LastBranchFile)) {
    $CurrentBranch = Get-BranchName $PrdFile
    $LastBranch = Get-Content $LastBranchFile -ErrorAction SilentlyContinue

    if ($CurrentBranch -and $LastBranch -and ($CurrentBranch -ne $LastBranch)) {
        $Date = Get-Date -Format "yyyy-MM-dd"
        $FolderName = $LastBranch -replace '^ralph/', ''
        $ArchiveFolder = Join-Path $ArchiveDir "$Date-$FolderName"

        Write-Host "Archiving previous run: $LastBranch"
        New-Item -ItemType Directory -Path $ArchiveFolder -Force | Out-Null
        if (Test-Path $PrdFile) { Copy-Item $PrdFile $ArchiveFolder }
        if (Test-Path $ProgressFile) { Copy-Item $ProgressFile $ArchiveFolder }
        Write-Host "   Archived to: $ArchiveFolder"

        "# Ralph Progress Log" | Out-File $ProgressFile -Encoding utf8
        "Started: $(Get-Date)" | Out-File $ProgressFile -Encoding utf8 -Append
        "---" | Out-File $ProgressFile -Encoding utf8 -Append
    }
}

if (Test-Path $PrdFile) {
    $CurrentBranch = Get-BranchName $PrdFile
    if ($CurrentBranch) {
        $CurrentBranch | Out-File $LastBranchFile -Encoding utf8
    }
}

if (-not (Test-Path $ProgressFile)) {
    "# Ralph Progress Log" | Out-File $ProgressFile -Encoding utf8
    "Started: $(Get-Date)" | Out-File $ProgressFile -Encoding utf8 -Append
    "---" | Out-File $ProgressFile -Encoding utf8 -Append
}

$TotalCount = Get-TotalCount
$CompletedCount = Get-CompletedCount

if ($CompletedCount -eq $TotalCount -and $TotalCount -gt 0) {
    Write-Host "All stories are already complete! ($CompletedCount/$TotalCount)" -ForegroundColor Green
    exit 0
}

Write-Host "Starting Ralph - Tool: $Tool - Max iterations: $MaxIterations" -ForegroundColor Cyan
Write-Host "Progress: $CompletedCount/$TotalCount stories complete" -ForegroundColor Cyan

if ($Tool -eq "trae") {
    Write-Host ""
    Write-Host "===============================================================" -ForegroundColor Yellow
    Write-Host "  Ralph Trae Mode - Interactive" -ForegroundColor Yellow
    Write-Host "===============================================================" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "In Trae mode, Ralph generates a prompt for each story." -ForegroundColor White
    Write-Host "Copy the prompt into Trae's chat to have the AI implement it." -ForegroundColor White
    Write-Host "After the AI finishes, come back here and confirm completion." -ForegroundColor White
    Write-Host ""

    for ($i = 1; $i -le $MaxIterations; $i++) {
        $Story = Get-NextStory
        if ($null -eq $Story) {
            Write-Host ""
            Write-Host "Ralph completed all tasks!" -ForegroundColor Green
            $FinalCompleted = Get-CompletedCount
            $FinalTotal = Get-TotalCount
            Write-Host "Completed: $FinalCompleted/$FinalTotal stories" -ForegroundColor Green
            exit 0
        }

        $CompletedCount = Get-CompletedCount
        Write-Host ""
        Write-Host "===============================================================" -ForegroundColor Cyan
        Write-Host "  Story $i of $MaxIterations: $($Story.id) - $($Story.title)" -ForegroundColor Cyan
        Write-Host "  Progress: $CompletedCount/$TotalCount complete" -ForegroundColor Cyan
        Write-Host "===============================================================" -ForegroundColor Cyan
        Write-Host ""
        Write-Host "  Priority: $($Story.priority)" -ForegroundColor White
        Write-Host "  Description: $($Story.description)" -ForegroundColor White
        Write-Host ""
        Write-Host "  Acceptance Criteria:" -ForegroundColor White
        foreach ($c in $Story.acceptanceCriteria) {
            Write-Host "    - [ ] $c" -ForegroundColor Gray
        }
        Write-Host ""

        $PrdJson = Get-Content $PrdFile -Raw | ConvertFrom-Json
        Write-TraePrompt -Story $Story -PrdJson $PrdJson

        Write-Host "  Prompt saved to: $TraePromptFile" -ForegroundColor Yellow
        Write-Host ""
        Write-Host "  >>> Copy the prompt below into Trae's chat <<<" -ForegroundColor Yellow
        Write-Host ""
        Write-Host "---------------------------------------------------------------" -ForegroundColor DarkGray
        $TraeContent = Get-Content $TraePromptFile -Raw
        Write-Host $TraeContent
        Write-Host "---------------------------------------------------------------" -ForegroundColor DarkGray
        Write-Host ""

        $Answer = Read-Host "  Did the AI complete this story? (y/n/s=skip/q=quit)"
        switch ($Answer.ToLower()) {
            "y" {
                $PrdRaw = Get-Content $PrdFile -Raw
                $PrdObj = $PrdRaw | ConvertFrom-Json
                foreach ($s in $PrdObj.userStories) {
                    if ($s.id -eq $Story.id) {
                        $s.passes = $true
                        break
                    }
                }
                $PrdObj | ConvertTo-Json -Depth 10 | Out-File $PrdFile -Encoding utf8

                $ProgressEntry = "## $(Get-Date) - $($Story.id)`n- Completed: $($Story.title)`n- Marked as passed by user confirmation`n---"
                $ProgressEntry | Out-File $ProgressFile -Encoding utf8 -Append

                $NewCompleted = Get-CompletedCount
                Write-Host ""
                Write-Host "  Story $($Story.id) marked as complete! ($NewCompleted/$TotalCount)" -ForegroundColor Green
            }
            "s" {
                Write-Host "  Skipping $($Story.id)..." -ForegroundColor Yellow
            }
            "q" {
                Write-Host "  Ralph stopped by user." -ForegroundColor Yellow
                exit 0
            }
            default {
                Write-Host "  Story $($Story.id) NOT marked as complete. Will retry next iteration." -ForegroundColor Red
            }
        }
    }

    Write-Host ""
    Write-Host "Ralph reached max iterations ($MaxIterations)." -ForegroundColor Yellow
    $FinalCompleted = Get-CompletedCount
    Write-Host "Progress: $FinalCompleted/$TotalCount stories complete" -ForegroundColor Yellow
    exit 1

} else {
    for ($i = 1; $i -le $MaxIterations; $i++) {
        Write-Host ""
        Write-Host "==============================================================="
        Write-Host "  Ralph Iteration $i of $MaxIterations ($Tool)"
        Write-Host "==============================================================="

        if ($Tool -eq "amp") {
            $PromptFile = Join-Path $ScriptDir "prompt.md"
            $Output = Get-Content $PromptFile -Raw | amp --dangerously-allow-all 2>&1
            Write-Host $Output
        } else {
            $ClaudeFile = Join-Path $ScriptDir "CLAUDE.md"
            $Output = Get-Content $ClaudeFile -Raw | claude --dangerously-skip-permissions --print 2>&1
            Write-Host $Output
        }

        if ($Output -match "<promise>COMPLETE</promise>") {
            Write-Host ""
            Write-Host "Ralph completed all tasks!"
            Write-Host "Completed at iteration $i of $MaxIterations"
            exit 0
        }

        Write-Host "Iteration $i complete. Continuing..."
        Start-Sleep -Seconds 2
    }

    Write-Host ""
    Write-Host "Ralph reached max iterations ($MaxIterations) without completing all tasks."
    Write-Host "Check $ProgressFile for status."
    exit 1
}
