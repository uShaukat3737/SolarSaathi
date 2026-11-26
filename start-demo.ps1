#requires -Version 5.1
param(
    [ValidateRange(1024, 65535)]
    [int]$Port = 8765
)

$ErrorActionPreference = "Stop"
$repository = $PSScriptRoot
$python = Join-Path $repository ".venv\Scripts\python.exe"
$classifier = Join-Path $repository "checkpoints\classifier.pt"
$detector = Join-Path $repository "checkpoints\yolo_best.pt"

foreach ($requiredFile in @($python, $classifier, $detector)) {
    if (-not (Test-Path -LiteralPath $requiredFile -PathType Leaf)) {
        throw "Required file not found: $requiredFile"
    }
}

& $python -c "import cv2, PIL, torch, torchvision, ultralytics"
if ($LASTEXITCODE -ne 0) {
    throw "The .venv is missing an app dependency. See the Local environment section in README.md."
}

if ([string]::IsNullOrWhiteSpace($env:SOLARSAATHI_NASA_POWER_URL)) {
    $env:SOLARSAATHI_NASA_POWER_URL = "https://power.larc.nasa.gov/api/temporal/hourly/point"
}

$localAppData = Join-Path $env:LOCALAPPDATA "SolarSaathi"
$certificateDirectory = Join-Path $localAppData "tls"
$logDirectory = Join-Path $localAppData "logs"
[void](New-Item -ItemType Directory -Path $certificateDirectory, $logDirectory -Force)

$certificatePath = Join-Path $certificateDirectory "localhost.crt"
$privateKeyPath = Join-Path $certificateDirectory "localhost.key"
$stdoutPath = Join-Path $logDirectory "server.out.log"
$stderrPath = Join-Path $logDirectory "server.err.log"

if ((Test-Path -LiteralPath $certificatePath) -xor (Test-Path -LiteralPath $privateKeyPath)) {
    throw "The local TLS certificate is incomplete. Remove both files from $certificateDirectory and rerun this script."
}

if (-not (Test-Path -LiteralPath $certificatePath)) {
    if (-not ("SolarSaathiPemWriter" -as [type])) {
        Add-Type -Language CSharp -TypeDefinition @"
using System;
using System.Collections.Generic;
using System.IO;
using System.Security.Cryptography;
using System.Text;

public static class SolarSaathiPemWriter
{
    public static string ExportPem(string label, byte[] der)
    {
        string encoded = Convert.ToBase64String(der);
        StringBuilder pem = new StringBuilder();
        pem.AppendLine("-----BEGIN " + label + "-----");
        for (int offset = 0; offset < encoded.Length; offset += 64)
        {
            pem.AppendLine(encoded.Substring(offset, Math.Min(64, encoded.Length - offset)));
        }
        pem.AppendLine("-----END " + label + "-----");
        return pem.ToString();
    }

    public static string ExportRsaPrivateKey(RSAParameters key)
    {
        byte[][] values = new byte[][]
        {
            Integer(new byte[] { 0 }),
            Integer(key.Modulus),
            Integer(key.Exponent),
            Integer(key.D),
            Integer(key.P),
            Integer(key.Q),
            Integer(key.DP),
            Integer(key.DQ),
            Integer(key.InverseQ)
        };
        return ExportPem("RSA PRIVATE KEY", Element(0x30, Concatenate(values)));
    }

    private static byte[] Integer(byte[] value)
    {
        int first = 0;
        while (first < value.Length - 1 && value[first] == 0)
        {
            first++;
        }

        bool needsSignByte = (value[first] & 0x80) != 0;
        byte[] normalized = new byte[value.Length - first + (needsSignByte ? 1 : 0)];
        Buffer.BlockCopy(value, first, normalized, needsSignByte ? 1 : 0, value.Length - first);
        return Element(0x02, normalized);
    }

    private static byte[] Element(byte tag, byte[] value)
    {
        using (MemoryStream stream = new MemoryStream())
        {
            stream.WriteByte(tag);
            byte[] length = EncodeLength(value.Length);
            stream.Write(length, 0, length.Length);
            stream.Write(value, 0, value.Length);
            return stream.ToArray();
        }
    }

    private static byte[] EncodeLength(int length)
    {
        if (length < 128)
        {
            return new byte[] { (byte)length };
        }

        List<byte> bytes = new List<byte>();
        while (length > 0)
        {
            bytes.Insert(0, (byte)(length & 0xff));
            length >>= 8;
        }

        byte[] encoded = new byte[bytes.Count + 1];
        encoded[0] = (byte)(0x80 | bytes.Count);
        bytes.CopyTo(encoded, 1);
        return encoded;
    }

    private static byte[] Concatenate(byte[][] values)
    {
        using (MemoryStream stream = new MemoryStream())
        {
            foreach (byte[] value in values)
            {
                stream.Write(value, 0, value.Length);
            }
            return stream.ToArray();
        }
    }
}
"@
    }

    $certificate = $null
    $rsa = $null
    try {
        $certificate = New-SelfSignedCertificate `
            -DnsName "localhost" `
            -CertStoreLocation "Cert:\CurrentUser\My" `
            -KeyAlgorithm RSA `
            -KeyLength 2048 `
            -KeyExportPolicy Exportable `
            -HashAlgorithm SHA256 `
            -KeyUsage DigitalSignature, KeyEncipherment `
            -NotAfter (Get-Date).AddYears(2)

        $rsa = [System.Security.Cryptography.X509Certificates.RSACertificateExtensions]::GetRSAPrivateKey($certificate)
        if (-not $rsa) {
            throw "Could not read the generated TLS certificate's private key."
        }
        $privateKey = [SolarSaathiPemWriter]::ExportRsaPrivateKey(
            $rsa.ExportParameters($true)
        )
        $publicCertificate = [SolarSaathiPemWriter]::ExportPem(
            "CERTIFICATE",
            $certificate.Export([System.Security.Cryptography.X509Certificates.X509ContentType]::Cert)
        )
        [System.IO.File]::WriteAllText($privateKeyPath, $privateKey, [System.Text.Encoding]::ASCII)
        [System.IO.File]::WriteAllText($certificatePath, $publicCertificate, [System.Text.Encoding]::ASCII)
    }
    finally {
        if ($rsa) {
            $rsa.Dispose()
        }
        if ($certificate) {
            Remove-Item -LiteralPath "Cert:\CurrentUser\My\$($certificate.Thumbprint)" -Force -ErrorAction SilentlyContinue
            $certificate.Dispose()
        }
    }
}

& $python -c "import ssl, sys; ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER).load_cert_chain(sys.argv[1], sys.argv[2])" $certificatePath $privateKeyPath
if ($LASTEXITCODE -ne 0) {
    throw "The local TLS certificate could not be loaded."
}

$url = "https://localhost:$Port/"
$arguments = "-m app serve --port $Port --tls-cert `"$certificatePath`" --tls-key `"$privateKeyPath`""
$server = $null

try {
    $server = Start-Process `
        -FilePath $python `
        -ArgumentList $arguments `
        -WorkingDirectory $repository `
        -RedirectStandardOutput $stdoutPath `
        -RedirectStandardError $stderrPath `
        -PassThru

    $deadline = (Get-Date).AddSeconds(90)
    $ready = $false
    while ((Get-Date) -lt $deadline) {
        if ($server.HasExited) {
            $serverError = if (Test-Path -LiteralPath $stderrPath) {
                Get-Content -LiteralPath $stderrPath -Raw
            } else {
                "No server error log was written."
            }
            throw "SolarSaathi exited during startup. $serverError"
        }

        $startupMessage = "SolarSaathi listening at https://localhost:$Port/"
        $serverLog = if (Test-Path -LiteralPath $stderrPath) {
            Get-Content -LiteralPath $stderrPath -Raw
        } else {
            ""
        }
        if ($serverLog -and $serverLog.Contains($startupMessage)) {
            $ready = $true
            break
        }
        Start-Sleep -Milliseconds 250
    }

    if (-not $ready) {
        throw "SolarSaathi did not start within 90 seconds. Check $stderrPath"
    }

    Start-Process $url
    Write-Host "SolarSaathi is live at $url"
    Write-Host "Classifier, YOLO detector, local guidance, and NASA POWER CSV analysis are configured."
    Write-Host "Hosted guidance is used only if its environment variables are already set."
    Write-Host "A browser certificate warning may appear because this local certificate is self-signed."
    Write-Host "Server logs: $logDirectory"
    Write-Host "Press Ctrl+C in this window to stop SolarSaathi. Server PID: $($server.Id)"
    Wait-Process -Id $server.Id
}
finally {
    if ($server -and -not $server.HasExited) {
        Stop-Process -Id $server.Id -Force
    }
}
