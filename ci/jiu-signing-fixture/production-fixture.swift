import Foundation
import Security
import CryptoKit

func fail(_ s: String) -> Never { print(s); exit(1) }
let a = CommandLine.arguments
guard a.count == 7, ProcessInfo.processInfo.environment["GITHUB_ACTIONS"] == "true",
      ProcessInfo.processInfo.environment["RUNNER_ENVIRONMENT"] == "github-hosted",
      SecKeychainSetUserInteractionAllowed(false) == errSecSuccess else { fail("HOSTED_PRECONDITION_FAILED") }
let keychainPath = a[1], signer = a[2], adversary = a[3], source = a[4], manifest = a[5], bootstrap = a[6]
guard !FileManager.default.fileExists(atPath:keychainPath), !FileManager.default.fileExists(atPath:keychainPath+"-db") else { fail("FIXTURE_EXISTS") }
var password = [UInt8](repeating:0,count:32)
guard SecRandomCopyBytes(kSecRandomDefault,password.count,&password) == errSecSuccess else { fail("RANDOM_FAILED") }
var kc: SecKeychain?
let created = password.withUnsafeBytes { SecKeychainCreate(keychainPath, UInt32(password.count), $0.baseAddress, false, nil, &kc) }
guard created == errSecSuccess, let kc else { fail("CREATE_KEYCHAIN_FAILED \(created)") }
let unlocked = password.withUnsafeBytes { SecKeychainUnlock(kc, UInt32(password.count), $0.baseAddress, true) }
password.withUnsafeMutableBytes { $0.initializeMemory(as:UInt8.self,repeating:0) }
guard unlocked == errSecSuccess else { fail("UNLOCK_FAILED \(unlocked)") }
let tag = "synthetic.hosted.signing.fixture"
let directory = URL(fileURLWithPath:keychainPath).deletingLastPathComponent()
let publicDER = directory.appendingPathComponent("fixture-spki.der").path
func run(_ executable:String,_ arguments:[String]) -> Int32 {
    let p=Process(); p.executableURL=URL(fileURLWithPath:executable); p.arguments=arguments
    do { try p.run(); p.waitUntilExit(); return p.terminationStatus } catch { return -1 }
}
func digest(_ path:String) -> String {
    guard let data=try? Data(contentsOf:URL(fileURLWithPath:path)) else { fail("FIXTURE_INPUT_MISSING") }
    return SHA256.hash(data:data).map { String(format:"%02x",$0) }.joined()
}
guard run(signer,["create",keychainPath,tag,publicDER]) == 0 else { fail("CREATOR_FAILED") }
let manifestSig=directory.appendingPathComponent("fixture-manifest.sig").path
let bootstrapSig=directory.appendingPathComponent("fixture-bootstrap.sig").path
guard run(signer,["sign",keychainPath,tag,manifest,digest(manifest),manifestSig]) == 0 else { fail("MANIFEST_SIGN_FAILED") }
guard run(adversary,["probe",keychainPath]) == 0 else { fail("NATIVE_DENIAL_FAILED") }
guard run("/usr/bin/swift",["-D","ADVERSARY",source,"probe",keychainPath]) == 0 else { fail("INTERPRETER_DENIAL_FAILED") }
guard run(signer,["sign",keychainPath,tag,bootstrap,digest(bootstrap),bootstrapSig]) == 0 else { fail("BOOTSTRAP_SIGN_FAILED") }
let bad=directory.appendingPathComponent("fixture-bad.sig").path
guard run(signer,["sign",keychainPath,tag,manifest,String(repeating:"0",count:64),bad]) != 0,
      !FileManager.default.fileExists(atPath:bad) else { fail("BAD_DIGEST_ACCEPTED") }
_ = SecKeychainLock(kc)
print("EXACT_NATIVE_CREATE_REOPEN_DENIAL_AND_DIGEST_PASS")
