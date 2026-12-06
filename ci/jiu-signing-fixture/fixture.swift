import Foundation
import Security

// Only for an ephemeral hosted VM and an explicit newly created test keychain.
// Never accepts a real key, payload, account identifier, or secret as input.
func die(_ message: String) -> Never { print(message); exit(1) }
let tag = Data("synthetic.hosted.signing.fixture".utf8)
let message = Data("synthetic fixture message".utf8)
let args = CommandLine.arguments
guard args.count >= 3, SecKeychainSetUserInteractionAllowed(false) == errSecSuccess else { die("interaction_disable_failed") }
let operation = args[1], path = args[2]

func openKey() -> SecKey? {
    var keychain: SecKeychain?
    guard SecKeychainOpen(path, &keychain) == errSecSuccess, let keychain else { return nil }
    let query: [String: Any] = [kSecClass as String: kSecClassKey, kSecAttrKeyType as String: kSecAttrKeyTypeECSECPrimeRandom,
        kSecAttrKeyClass as String: kSecAttrKeyClassPrivate, kSecAttrApplicationTag as String: tag,
        kSecMatchSearchList as String: [keychain], kSecReturnRef as String: true, kSecMatchLimit as String: kSecMatchLimitOne]
    var result: CFTypeRef?
    guard SecItemCopyMatching(query as CFDictionary, &result) == errSecSuccess, let result,
          CFGetTypeID(result) == SecKeyGetTypeID() else { return nil }
    return (result as! SecKey)
}

func signAndVerify(_ key: SecKey) -> Bool {
    var error: Unmanaged<CFError>?
    guard let signature = SecKeyCreateSignature(key, .ecdsaSignatureMessageX962SHA256, message as CFData, &error),
          let publicKey = SecKeyCopyPublicKey(key) else { return false }
    return SecKeyVerifySignature(publicKey, .ecdsaSignatureMessageX962SHA256, message as CFData, signature, nil)
}

if operation == "probe" {
    guard let key = openKey() else { die("fixture_lookup_failed") }
    #if ADVERSARY
    let signed = signAndVerify(key)
    var error: Unmanaged<CFError>?
    let exported = SecKeyCopyExternalRepresentation(key, &error) != nil
    print("untrusted_sign=\(signed ? "ALLOWED" : "DENIED") untrusted_export=\(exported ? "ALLOWED" : "DENIED")")
    exit(!signed && !exported ? 0 : 1)
    #else
    let ok = signAndVerify(key)
    print("creator_cross_process_sign_verify=\(ok ? "PASS" : "FAIL")")
    exit(ok ? 0 : 1)
    #endif
}

#if !ADVERSARY
guard operation == "create", args.count == 5,
      ProcessInfo.processInfo.environment["GITHUB_ACTIONS"] == "true",
      ProcessInfo.processInfo.environment["RUNNER_ENVIRONMENT"] == "github-hosted",
      !FileManager.default.fileExists(atPath: path), !FileManager.default.fileExists(atPath: path + "-db") else {
    die("hosted_fixture_precondition_failed")
}
var password = [UInt8](repeating: 0, count: 32)
guard SecRandomCopyBytes(kSecRandomDefault, password.count, &password) == errSecSuccess else { die("random_failed") }
var keychain: SecKeychain?
let created = password.withUnsafeBytes { SecKeychainCreate(path, UInt32(password.count), $0.baseAddress, false, nil, &keychain) }
guard created == errSecSuccess, let keychain else { die("fixture_keychain_create_failed_\(created)") }
let unlocked = password.withUnsafeBytes { SecKeychainUnlock(keychain, UInt32(password.count), $0.baseAddress, true) }
password.withUnsafeMutableBytes { $0.initializeMemory(as: UInt8.self, repeating: 0) }
guard unlocked == errSecSuccess else { die("fixture_unlock_failed_\(unlocked)") }
var publicKey: SecKey?, privateKey: SecKey?
let config: [String: Any] = [kSecAttrKeyType as String: kSecAttrKeyTypeECSECPrimeRandom, kSecAttrKeySizeInBits as String: 256,
    kSecUseKeychain as String: keychain, kSecPrivateKeyAttrs as String: [kSecAttrIsPermanent as String: true,
    kSecAttrApplicationTag as String: tag, kSecAttrLabel as String: "Synthetic hosted fixture"]]
let generated = SecKeyGeneratePair(config as CFDictionary, &publicKey, &privateKey)
guard generated == errSecSuccess else { die("fixture_generation_failed_\(generated)") }
privateKey = nil
func child(_ executable: String) -> Int32 {
    let p = Process(); p.executableURL = URL(fileURLWithPath: executable); p.arguments = ["probe", path]
    do { try p.run(); p.waitUntilExit(); return p.terminationStatus } catch { return -1 }
}
let selfPath = URL(fileURLWithPath: args[0]).standardizedFileURL.path
func interpreterProbe() -> Int32 {
    let p = Process(); p.executableURL = URL(fileURLWithPath: "/usr/bin/swift")
    p.arguments = ["-D", "ADVERSARY", args[4], "probe", path]
    do { try p.run(); p.waitUntilExit(); return p.terminationStatus } catch { return -1 }
}
let first = child(selfPath), adversary = child(args[3]), interpreter = interpreterProbe(), second = child(selfPath)
_ = SecKeychainLock(keychain)
guard first == 0, adversary == 0, interpreter == 0, second == 0 else { die("fixture_verification_incomplete") }
print("SYNTHETIC_HOSTED_FIXTURE_PASS")
#else
die("untrusted_fixture_only")
#endif
