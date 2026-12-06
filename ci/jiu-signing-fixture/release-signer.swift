import Foundation
import Security
import CryptoKit

func fail(_ message: String) -> Never { fputs(message + "\n", stderr); exit(1) }
guard SecKeychainSetUserInteractionAllowed(false) == errSecSuccess else { fail("INTERACTION_DISABLE_FAILED") }
let a = CommandLine.arguments
guard a.count >= 5 else { fail("USAGE: create KEYCHAIN TAG PUBLIC_DER | sign KEYCHAIN TAG INPUT SHA256 SIGNATURE_DER") }
let operation = a[1], path = a[2], tag = Data(a[3].utf8)
guard !tag.isEmpty, tag.count <= 128 else { fail("INVALID_TAG") }
var opened: SecKeychain?
let openStatus = SecKeychainOpen(path, &opened)
guard openStatus == errSecSuccess, let kc = opened else { fail("KEYCHAIN_OPEN_FAILED \(openStatus)") }
func findKey() -> (OSStatus, SecKey?) {
    let q: [String: Any] = [kSecClass as String:kSecClassKey, kSecAttrKeyType as String:kSecAttrKeyTypeECSECPrimeRandom,
        kSecAttrKeyClass as String:kSecAttrKeyClassPrivate, kSecAttrApplicationTag as String:tag,
        kSecMatchSearchList as String:[kc], kSecReturnRef as String:true, kSecMatchLimit as String:kSecMatchLimitOne]
    var result: CFTypeRef?
    let status = SecItemCopyMatching(q as CFDictionary, &result)
    guard status == errSecSuccess, let result, CFGetTypeID(result) == SecKeyGetTypeID() else { return (status,nil) }
    return (status, result as! SecKey)
}
func output(_ data: Data, _ path: String) {
    do { try data.write(to: URL(fileURLWithPath:path), options:.withoutOverwriting) } catch { fail("OUTPUT_WRITE_FAILED") }
}
if operation == "create" {
    guard a.count == 5 else { fail("BAD_ARGUMENTS") }
    guard !FileManager.default.fileExists(atPath:a[4]) else { fail("OUTPUT_EXISTS") }
    let (status, _) = findKey()
    guard status == errSecItemNotFound else { fail("TAG_NOT_ABSENT \(status)") }
    var pub: SecKey?, priv: SecKey?
    let config: [String: Any] = [kSecAttrKeyType as String:kSecAttrKeyTypeECSECPrimeRandom, kSecAttrKeySizeInBits as String:256,
        kSecUseKeychain as String:kc, kSecPrivateKeyAttrs as String:[kSecAttrIsPermanent as String:true,
        kSecAttrApplicationTag as String:tag, kSecAttrLabel as String:"Jiusera Release Signing P256 v2"]]
    let result = SecKeyGeneratePair(config as CFDictionary, &pub, &priv)
    guard result == errSecSuccess, let pub else { fail("CREATE_FAILED \(result)") }
    priv = nil
    var err: Unmanaged<CFError>?
    guard let point = SecKeyCopyExternalRepresentation(pub, &err) as Data?, point.count == 65, point.first == 4 else { fail("PUBLIC_POINT_FAILED") }
    let prefix: [UInt8] = [0x30,0x59,0x30,0x13,0x06,0x07,0x2a,0x86,0x48,0xce,0x3d,0x02,0x01,0x06,0x08,0x2a,0x86,0x48,0xce,0x3d,0x03,0x01,0x07,0x03,0x42,0x00]
    let der = Data(prefix) + point
    output(der, a[4])
    print("PUBLIC_SPKI_SHA256=" + SHA256.hash(data:der).map { String(format:"%02x", $0) }.joined())
} else if operation == "sign" {
    guard a.count == 7, a[5].count == 64, a[5].allSatisfy({ "0123456789abcdef".contains($0) }) else { fail("BAD_ARGUMENTS") }
    guard !FileManager.default.fileExists(atPath:a[6]) else { fail("OUTPUT_EXISTS") }
    let input: Data
    do { input = try Data(contentsOf:URL(fileURLWithPath:a[4])) } catch { fail("INPUT_READ_FAILED") }
    guard input.count > 0, input.count <= 8_388_608 else { fail("INPUT_SIZE_REJECTED") }
    let digest = SHA256.hash(data:input).map { String(format:"%02x", $0) }.joined()
    guard digest == a[5] else { fail("INPUT_SHA256_MISMATCH") }
    let (status,key) = findKey()
    guard status == errSecSuccess, let key else { fail("KEY_NOT_AVAILABLE \(status)") }
    var err: Unmanaged<CFError>?
    guard let signature = SecKeyCreateSignature(key, .ecdsaSignatureMessageX962SHA256, input as CFData, &err),
          let pub = SecKeyCopyPublicKey(key),
          SecKeyVerifySignature(pub, .ecdsaSignatureMessageX962SHA256, input as CFData, signature, nil) else { fail("SIGN_OR_VERIFY_FAILED") }
    output(signature as Data,a[6])
    print("SIGN_AND_VERIFY_PASS input_sha256=\(digest)")
} else { fail("BAD_OPERATION") }
