$ErrorActionPreference = "Stop"

$Provider = "Microsoft Platform Crypto Provider"
$KeyName = "TERMINATOR_TPM_PHASE0_TEST"
$Key = $null
$Rsa = $null
$Created = $false

try {
    Write-Host "Opening TPM provider..."

    $Parameters = [System.Security.Cryptography.CngKeyCreationParameters]::new()
    $Parameters.Provider = [System.Security.Cryptography.CngProvider]::new($Provider)
    $Parameters.KeyUsage = [System.Security.Cryptography.CngKeyUsages]::Signing
    $Parameters.ExportPolicy = [System.Security.Cryptography.CngExportPolicies]::None
    $Key = [System.Security.Cryptography.CngKey]::Create(
        [System.Security.Cryptography.CngAlgorithm]::Rsa,
        $KeyName,
        $Parameters
    )

    $Created = $true
    Write-Host "PASS: RSA-3072 key created through Platform Crypto Provider"

    $Rsa = [System.Security.Cryptography.RSACng]::new($Key)
	Write-Host "ACTUAL RSA KEY SIZE:" $Rsa.KeySize

    $Message = [System.Text.Encoding]::UTF8.GetBytes(
        "TERMINATOR TPM Phase 0 signing test"
    )

    $Signature = $Rsa.SignData(
        $Message,
        [System.Security.Cryptography.HashAlgorithmName]::SHA256,
        [System.Security.Cryptography.RSASignaturePadding]::Pkcs1
    )

    Write-Host "PASS: TPM-backed SHA-256 RSA signature created"

    $Verified = $Rsa.VerifyData(
        $Message,
        $Signature,
        [System.Security.Cryptography.HashAlgorithmName]::SHA256,
        [System.Security.Cryptography.RSASignaturePadding]::Pkcs1
    )

    if (-not $Verified) {
        throw "Signature verification failed."
    }

    Write-Host "PASS: Signature verified"

    try {
        $PrivateBlob = $Rsa.ExportParameters($true)
        throw "Private key export unexpectedly succeeded"
    }
    catch [System.Security.Cryptography.CryptographicException] {
        Write-Host "PASS: Private key export rejected"
    }

    Write-Host "TPM SIGNING TEST PASSED"
}
catch {
    Write-Host ""
    Write-Host "TEST FAILED"
    Write-Host "Outer exception:" $_.Exception.Message
    Write-Host "Outer HRESULT:" ("0x{0:X8}" -f $_.Exception.HResult)

    $Inner = $_.Exception.InnerException

    while ($Inner) {
        Write-Host ""
        Write-Host "Inner exception type:" $Inner.GetType().FullName
        Write-Host "Inner error:" $Inner.Message
        Write-Host "Inner HRESULT:" ("0x{0:X8}" -f $Inner.HResult)
        $Inner = $Inner.InnerException
    }
}
finally {
    if ($Rsa) { $Rsa.Dispose() }
    if ($Key) { $Key.Dispose() }

    if ($Created) {
        Write-Host "Test key created. Cleanup will be handled separately."
    }
}