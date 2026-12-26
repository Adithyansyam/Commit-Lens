import { FirebaseError } from "firebase/app";
import {
  createUserWithEmailAndPassword,
  GithubAuthProvider,
  onAuthStateChanged,
  signInWithEmailAndPassword,
  signInWithPopup,
  signOut,
  updateProfile,
  type User,
} from "firebase/auth";
import { doc, getDoc, serverTimestamp, setDoc } from "firebase/firestore";
import { api } from "@/lib/api";
import { getFirebaseAuth, getFirebaseFirestore } from "@/lib/firebase";

export interface UserProfile {
  uid: string;
  email: string;
  displayName: string | null;
  photoURL: string | null;
  provider: string;
  githubUsername: string | null;
}

function resolveEmail(user: User): string | null {
  // GitHub accounts can have no top-level email until the primary address
  // is exposed; the provider record usually carries it.
  return user.email ?? user.providerData.find((p) => p.email)?.email ?? null;
}

function buildProfile(user: User): UserProfile {
  const githubProvider = user.providerData.find((p) => p.providerId === "github.com");
  const provider = githubProvider ? "github" : "password";

  return {
    uid: user.uid,
    email: resolveEmail(user) ?? "",
    displayName: user.displayName,
    photoURL: user.photoURL,
    provider,
    githubUsername: githubProvider?.displayName ?? null,
  };
}

/**
 * Persists the signed-in user to Firestore (users/{uid}) and exchanges the
 * Firebase ID token for a backend API session token.
 * `githubAccessToken` is forwarded to the backend only; it is never written
 * to Firestore.
 */
async function completeFirebaseSignIn(user: User, githubAccessToken?: string | null) {
  const profile = buildProfile(user);
  if (!profile.email) {
    throw new Error(
      "Your GitHub account did not expose an email address. Make sure a primary email is set and public on GitHub, then try again.",
    );
  }

  const profileRef = doc(getFirebaseFirestore(), "users", user.uid);
  const existingProfile = await getDoc(profileRef);
  await setDoc(
    profileRef,
    {
      uid: profile.uid,
      email: profile.email,
      displayName: profile.displayName,
      photoURL: profile.photoURL,
      provider: profile.provider,
      githubUsername: profile.githubUsername,
      updatedAt: serverTimestamp(),
      lastLoginAt: serverTimestamp(),
      ...(existingProfile.exists() ? {} : { createdAt: serverTimestamp() }),
    },
    { merge: true },
  );

  const idToken = await user.getIdToken();
  const response = await api.post<{ access_token: string }>("/auth/firebase-session", {
    id_token: idToken,
    ...(githubAccessToken ? { github_access_token: githubAccessToken } : {}),
  });
  localStorage.setItem("token", response.data.access_token);
}

export async function registerWithEmail(name: string, email: string, password: string) {
  const credential = await createUserWithEmailAndPassword(getFirebaseAuth(), email, password);
  await updateProfile(credential.user, { displayName: name });
  await completeFirebaseSignIn(credential.user);
}

export async function signInWithEmail(email: string, password: string) {
  const credential = await signInWithEmailAndPassword(getFirebaseAuth(), email, password);
  await completeFirebaseSignIn(credential.user);
}

export async function signInWithGitHub() {
  const provider = new GithubAuthProvider();
  provider.addScope("user:email");
  provider.setCustomParameters({ allow_signup: "true" });

  const credential = await signInWithPopup(getFirebaseAuth(), provider);
  const githubCredential = GithubAuthProvider.credentialFromResult(credential);
  await completeFirebaseSignIn(credential.user, githubCredential?.accessToken ?? null);
}

export async function signOutUser() {
  localStorage.removeItem("token");
  await signOut(getFirebaseAuth());
}

/**
 * Resolves the active Firebase user and their Firestore profile, or null when
 * nobody is signed in. Rejects if Firebase configuration is missing.
 */
export async function getCurrentUserProfile(): Promise<UserProfile | null> {
  const auth = getFirebaseAuth();
  const user = await new Promise<User | null>((resolve) => {
    const unsubscribe = onAuthStateChanged(auth, (current) => {
      unsubscribe();
      resolve(current);
    });
  });

  if (!user) {
    return null;
  }

  const profile = buildProfile(user);
  try {
    const snapshot = await getDoc(doc(getFirebaseFirestore(), "users", user.uid));
    if (snapshot.exists()) {
      const data = snapshot.data();
      return {
        uid: user.uid,
        email: data.email ?? profile.email,
        displayName: data.displayName ?? profile.displayName,
        photoURL: data.photoURL ?? profile.photoURL,
        provider: data.provider ?? profile.provider,
        githubUsername: data.githubUsername ?? profile.githubUsername,
      };
    }
  } catch {
    // Firestore read problems should not break the dashboard; fall back to the
    // Firebase Auth record.
  }
  return profile;
}

export function getFirebaseAuthErrorMessage(error: unknown, fallback: string) {
  if (error instanceof FirebaseError) {
    const messages: Record<string, string> = {
      "auth/email-already-in-use": "An account already exists with this email address.",
      "auth/invalid-credential": "The email or password is incorrect.",
      "auth/weak-password": "Choose a password with at least 6 characters.",
      "auth/operation-not-allowed": "This sign-in method is not enabled in Firebase Authentication.",
      "auth/unauthorized-domain": "This domain is not authorized in Firebase Authentication.",
      "auth/popup-closed-by-user": "The GitHub sign-in window was closed before finishing.",
      "auth/popup-blocked": "Your browser blocked the GitHub sign-in popup. Allow popups and try again.",
      "auth/account-exists-with-different-credential":
        "This email is already registered with another sign-in method. Sign in with that method first, then link GitHub from your account settings.",
    };
    return messages[error.code] ?? fallback;
  }

  return error instanceof Error ? error.message : fallback;
}
