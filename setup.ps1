$ErrorActionPreference = 'Stop'
$uvCommand = Get-Command uv.exe -ErrorAction SilentlyContinue
$folder = $null
$savedPreference = $env:UV_PYTHON_PREFERENCE
$savedEncoding = $env:PYTHONUTF8
try {
    if ($uvCommand) { $uvbin = $uvCommand.Source }
    else {
        $arch = [System.Runtime.InteropServices.RuntimeInformation]::OSArchitecture.ToString().ToUpperInvariant()
        switch ($arch) {
            'X64' { $url='https://files.pythonhosted.org/packages/7c/9d/714523188aea3054644d8e69ae8089aac70325a3cee2d3d05509d4f23398/uv-0.13.6-py3-none-win_amd64.whl'; $hash='7c9bc35ccb65932d8dc10a0669f9c805eaa3c9827ce18ecbecb1bd67944b2cdf' }
            'ARM64' { $url='https://files.pythonhosted.org/packages/6a/7d/5ebb4cccbb11ae9e10f6cda704ce382722ab9dc68c9280a5b810378aee3e/uv-0.13.6-py3-none-win_arm64.whl'; $hash='722c7f96803f115e53918b8ee8858d1680ea6077c614b6db750747d709ab8d9a' }
            default { throw 'A 64-bit system is required.' }
        }
        $folder = Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString('N'))
        New-Item -ItemType Directory -Path $folder | Out-Null
        $file = Join-Path $folder 'uv.zip'
        Invoke-WebRequest -Uri $url -OutFile $file -UseBasicParsing -TimeoutSec 200
        if ((Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash -ne $hash) { throw 'Bootstrap hash mismatch' }
        Add-Type -AssemblyName System.IO.Compression.FileSystem
        $zip = [IO.Compression.ZipFile]::OpenRead($file)
        $uvbin = Join-Path $folder 'uv.exe'
        try {
            $entry = $zip.Entries | Where-Object { $_.FullName -like '*/scripts/uv.exe' } | Select-Object -First 1
            if (!$entry) { throw 'The uv executable is missing.' }
            [IO.Compression.ZipFileExtensions]::ExtractToFile($entry,$uvbin)
        } finally { $zip.Dispose() }
    }
    $env:UV_PYTHON_PREFERENCE=$null
    $env:PYTHONUTF8='1'
    & $uvbin run --no-config --no-project --managed-python --python 3.12 (Join-Path $PSScriptRoot 'install.py') --uv $uvbin @args
    $result = $LASTEXITCODE
} finally {
    $env:UV_PYTHON_PREFERENCE = $savedPreference
    $env:PYTHONUTF8 = $savedEncoding
    if ($folder) {
        foreach ($name in @('uv.zip','uv.exe')) {
            $item=Join-Path $folder $name
            if (Test-Path -LiteralPath $item) { Remove-Item -LiteralPath $item }
        }
        [IO.Directory]::Delete($folder)
    }
}
exit $result
