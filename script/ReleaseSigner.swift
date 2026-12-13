// Maintainer-only. No private key is stored in the repo, package, or output.
// Keep the compiled executable for the lifetime of the signing identity.
import Foundation
import Security

let tag = Data("io.github.gioguidi.LocalTable.release-signing.v1".utf8)
func fail(_ message: String) -> Never {
    FileHandle.standardError.write(Data((message + "\n").utf8))
    exit(1)
}
func lookup() -> SecKey? {
    let query: [CFString:Any] = [
        kSecClass:kSecClassKey, kSecAttrKeyClass:kSecAttrKeyClassPrivate,
        kSecAttrKeyType:kSecAttrKeyTypeECSECPrimeRandom, kSecAttrApplicationTag:tag,
        kSecReturnRef:true
    ]
    var item: CFTypeRef?
    let status = SecItemCopyMatching(query as CFDictionary, &item)
    if status == errSecItemNotFound { return nil }
    guard status == errSecSuccess, let item else { fail("Signing key lookup failed (\(status)).") }
    return (item as! SecKey)
}
func create() -> SecKey {
    let privateAttributes: [CFString:Any] = [
        kSecAttrIsPermanent:true, kSecAttrIsExtractable:false,
        kSecAttrApplicationTag:tag, kSecAttrLabel:"LocalTable release signing v1"
    ]
    let params: [CFString:Any] = [
        kSecAttrKeyType:kSecAttrKeyTypeECSECPrimeRandom, kSecAttrKeySizeInBits:256,
        kSecPrivateKeyAttrs:privateAttributes
    ]
    var error: Unmanaged<CFError>?
    guard let key = SecKeyCreateRandomKey(params as CFDictionary, &error) else {
        fail("Keychain creation failed. \(String(describing:error?.takeRetainedValue()))")
    }
    return key
}
func publicKey(_ privateKey: SecKey) -> Data {
    guard let pub = SecKeyCopyPublicKey(privateKey),
          let bytes = SecKeyCopyExternalRepresentation(pub,nil) as Data?,
          bytes.count == 65, bytes.first == 4 else { fail("Missing P-256 public key.") }
    // X.509 SubjectPublicKeyInfo, id-ecPublicKey + prime256v1.
    return Data([0x30,0x59,0x30,0x13,0x06,0x07,0x2a,0x86,0x48,0xce,0x3d,0x02,
                 0x01,0x06,0x08,0x2a,0x86,0x48,0xce,0x3d,0x03,0x01,0x07,0x03,0x42,0x00]) + bytes
}
guard CommandLine.arguments.count == 2 else { fail("Expected initialize, public, or sign.") }
let mode = CommandLine.arguments[1]
let existing = lookup()
if mode == "initialize" || mode == "public" {
    if existing == nil && mode == "public" { fail("Signing key is not available.") }
    let key = existing ?? create()
    print("-----BEGIN PUBLIC KEY-----")
    print(publicKey(key).base64EncodedString(options:[.lineLength64Characters,.endLineWithLineFeed]))
    print("-----END PUBLIC KEY-----")
} else if mode == "sign", let key = existing {
    let input = FileHandle.standardInput.readDataToEndOfFile()
    guard !input.isEmpty, input.count < 1_000_000,
          let bytes = SecKeyCreateSignature(key,.ecdsaSignatureMessageX962SHA256,input as CFData,nil)
          else { fail("Could not sign this manifest.") }
    print((bytes as Data).base64EncodedString())
} else {
    fail("Unknown action or missing release key. Never silently replace an existing key.")
}
