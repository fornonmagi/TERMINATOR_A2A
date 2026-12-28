$ErrorActionPreference = "Stop"

$Key = $null
$Rsa = $null

try {
    Write-Host "Testing TPM provider with default RSA parameters..."

    $Provider = [System.Security.Cryptography.CngProvider]::new(
        "Microsoft Platform Crypto Provider"
    )

    $Parameters = [System.Security.Cryptography.CngKeyCreationParameters]::new()
    $Parameters.Provider = $Provider
    $Parameters.ExportPolicy = [System.Security.Cryptography.CngExportPolicies]::None

    $Key = [System.Security.Cryptography.CngKey]::Create(
        [System.Security.Cryptography.CngAlgorithm]::Rsa,
        $null,
        $Parameters
    )

    Write-Host "PASS: Ephemeral RSA key created"

    $Rsa = [System.Security.Cryptography.RSACng]::new($Key)

    $KeySize = $Rsa.KeySize
    Write-Host "Generated RSA key size:" $KeySize

    $Message = [System.Text.Encoding]::UTF8.GetBytes(
        "TERMINATOR TPM provider probe"
    )

    $Signature = $Rsa.SignData(
        $Message,
        [System.Security.Cryptography.HashAlgorithmName]::SHA256,
        [System.Security.Cryptography.RSASignaturePadding]::Pkcs1
    )

    $Verified = $Rsa.VerifyData(
        $Message,
        $Signature,
        [System.Security.Cryptography.HashAlgorithmName]::SHA256,
        [System.Security.Cryptography.RSASignaturePadding]::Pkcs1
    )

    if (-not $Verified) {
        throw "Signature verification failed"
    }

    Write-Host "PASS: TPM provider signing and verification"

}
catch {
    Write-Host "PROBE FAILED:" $_.Exception.Message
    Write-Host "HRESULT:" ("0x{0:X8}" -f $_.Exception.HResult)
}
finally {
    if ($Rsa) { $Rsa.Dispose() }
    if ($Key) { $Key.Dispose() }
}