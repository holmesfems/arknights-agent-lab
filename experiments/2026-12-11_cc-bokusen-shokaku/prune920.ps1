# One pass over completed, routine 920 retries. Preview unless -Apply is given.
[CmdletBinding()]
param([switch]$Apply)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

$repo = (Get-Item -LiteralPath (Join-Path $PSScriptRoot '..\..')).FullName
function Get-RecordingDirectory([string]$Parent, [string]$Name) {
    $expected = [IO.Path]::GetFullPath((Join-Path $Parent $Name))
    $item = Get-Item -LiteralPath $expected -Force
    if (-not $item.PSIsContainer -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -or
        $item.FullName -ne $expected -or $item.Parent.FullName -ne $Parent) {
        throw "Unexpected directory $expected"
    }
    return $item.FullName
}
$tmp = Get-RecordingDirectory $repo 'tmp'
$cc = Get-RecordingDirectory $tmp 'cc'
$film = Get-RecordingDirectory $cc 'film'
$now = [datetime]::UtcNow
$ids = [Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
# Keep named examples from stage notes, tests and comparison tools, including
# base recordings needed to understand continued runs with an a/b/c suffix.
$references = @(Get-ChildItem -LiteralPath $PSScriptRoot -File -Recurse |
    Where-Object { $_.Extension -in '.md','.py','.sh','.ps1','.tsv' -and $_.Length -lt 8MB })
$references += @(Get-ChildItem -LiteralPath $repo -File -Filter '*.md')
$references += @(Get-Item -LiteralPath (Join-Path $cc 'v2_own.json'))
foreach ($doc in $references) {
    foreach ($match in [regex]::Matches([IO.File]::ReadAllText($doc.FullName), 'own[0-9]{3,7}')) {
        [void]$ids.Add($match.Value)
    }
}
$dirs = @(Get-ChildItem -LiteralPath $film -Directory)
foreach ($d in $dirs) {
    if ($d.Name -match '^(own[0-9]{3,7})[a-zA-Z]') { [void]$ids.Add($Matches[1]) }
}
$allowed = @('s21_wait_17','s21b_chil_cut','s25b_chil_cut','s67_pass_stamp',
             's70_wait_ascalon','s73_asc_s2','s74b_wait_knife_dp','s108_wait_tex2_s2')
$eligible = foreach ($d in $dirs) {
    if ($d.Name -notmatch '^own[0-9]{4,6}$' -or $ids.Contains($d.Name) -or
        ($d.Attributes -band [IO.FileAttributes]::ReparsePoint)) { continue }
    $dir = Get-RecordingDirectory $film $d.Name
    $video = Join-Path $dir 'battle.mp4'
    if (-not [IO.File]::Exists($video) -or -not [IO.File]::Exists((Join-Path $dir 'stop')) -or
        [IO.File]::Exists((Join-Path $dir 'end_screen.png')) -or
        [IO.File]::Exists((Join-Path $dir 'keep')) -or [IO.File]::Exists((Join-Path $dir 'keep.txt'))) { continue }
    $f = Get-Item -LiteralPath $video -Force
    if (($f.Attributes -band [IO.FileAttributes]::ReparsePoint) -or $f.IsReadOnly -or $f.Length -le 0) { continue }
    try {
        $lastLine = [IO.File]::ReadLines((Join-Path $dir 'index.jsonl')) | Select-Object -Last 1
        $end = ConvertFrom-Json -InputObject $lastLine -AsHashtable
        if ($end.id -notin $allowed -or $end.error -notlike 'unlucky:*' -or
            $null -eq $end.game_t -or $end.game_t -le 0 -or $end.game_t -ge 148 -or
            ($end.game_t -ge 100 -and $end.id -ne 's108_wait_tex2_s2')) { continue }
        $meta = ConvertFrom-Json -InputObject ([IO.File]::ReadAllText((Join-Path $dir 'battle.meta.json'))) -AsHashtable
        if ($meta.video -ne $video -or $meta.written -le 0 -or $meta.writer_error) { continue }
        $arguments = ConvertFrom-Json -InputObject ([IO.File]::ReadAllText((Join-Path $dir 'arguments.json')))
        if ($arguments[-1] -ne 'u09_shot' -or $arguments -notcontains '--to') { continue }
        $head = [IO.File]::ReadLines((Join-Path $dir 'plan.json')) | Select-Object -First 4
        if (($head -join '') -notmatch '"name"\s*:\s*"v2_full"') { continue }
    } catch { continue }
    [pscustomobject]@{
        Name = $d.Name
        Step = $end.id
        Time = $end.game_t
        Bytes = $f.Length
        Modified = $f.LastWriteTimeUtc
        AgeMinutes = [math]::Floor(($now - $f.LastWriteTimeUtc).TotalMinutes)
    }
}
# Keep three additional recent examples per reason, as well as the most
# recent 15 min. Only prune the 141 s automatic retries once two hours old.
$chosen = @(foreach ($group in ($eligible | Group-Object Step)) {
    $group.Group | Sort-Object Modified -Descending | Select-Object -Skip 3 |
        Where-Object { $_.AgeMinutes -ge 15 -and ($_.Time -lt 100 -or $_.AgeMinutes -ge 120) }
})
$chosen | Group-Object Step | ForEach-Object {
    [pscustomobject]@{Step=$_.Name; Files=$_.Count; GiB=[math]::Round(($_.Group | Measure-Object Bytes -Sum).Sum/1GB, 3)}
} | Format-Table -AutoSize
if (-not $chosen.Count) { Write-Output 'No eligible recordings'; return }
$bytes = ($chosen | Measure-Object Bytes -Sum).Sum
Write-Output ("Eligible {0} videos, {1:N3} GiB. Latest examples retained." -f $chosen.Count,($bytes/1GB))
if (-not $Apply) { return }

$auditDir = Get-RecordingDirectory $cc 'codex920'
$audit = Join-Path $auditDir ("prune920_" + $now.ToString("yyyyMMdd_HHmmss_fff") + ".csv")
$stream = [IO.File]::Open($audit, 'CreateNew', 'Write', 'Read')
$log = [IO.StreamWriter]::new($stream)
$log.AutoFlush = $true
$freed = 0L
$count = 0
try {
    $log.WriteLine('run,step,game_t,bytes,modified_utc')
    foreach ($entry in $chosen) {
        $dir = Get-RecordingDirectory $film $entry.Name
        $target = Join-Path $dir 'battle.mp4'
        $file = Get-Item -LiteralPath $target -Force
        if ($file.FullName -ne $target -or $file.DirectoryName -ne $dir -or
            ($file.Attributes -band [IO.FileAttributes]::ReparsePoint) -or $file.IsReadOnly -or
            $file.Length -ne $entry.Bytes -or $file.LastWriteTimeUtc -ne $entry.Modified -or
            -not [IO.File]::Exists((Join-Path $dir 'stop'))) { throw "Changed recording $target" }
        Remove-Item -LiteralPath $file.FullName -ErrorAction Stop
        if ([IO.File]::Exists($target)) { throw "Could not remove $target" }
        $log.WriteLine(('{0},{1},{2},{3},{4:o}' -f $entry.Name,$entry.Step,$entry.Time,$entry.Bytes,$entry.Modified))
        $freed += $entry.Bytes
        $count++
    }
} finally { $log.Dispose() }
Write-Output ("Removed {0} MP4 files, {1:N3} GiB. Audit {2}" -f $count,($freed/1GB),$audit)
