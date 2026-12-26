import { FirebaseError } from "firebase/app";
import {
  createUserWithEmailAndPassword,
  GithubAuthProvider,
  signInWithEmailAndPassword,
  signInWithPopup,
  updateProfile,
  type User,
} from "firebase/auth";
import { doc, getDoc, serverTimestamp, setDoc } from "firebase/firestore";
import { api } from "@/lib/api";
import { getFirebaseAuth, getFirebaseFirestore } from "@/lib/firebase";

async function completeFirebaseSignIn(user: User) {
  if (!user.email) {
    throw new Error("Your Firebase account must have an email address.");
  }

  const profileRef = doc(getFirebaseFirestore(), "users", user.uid);
  const existingProfile = await getDoc(profileRef);
  const profile = {
    uid: user.uid,
    email: user.email,
    displayName: user.displayName,
    photoURL: user.photoURL,
    updatedAt: serverTimestamp(),
    ...(existingProfile.exists() ? {} : { createdAt: serverTimestamp() }),
  };

  await setDoc(profileRef, profile, { merge: true });

  const idToken = await user.getIdToken();
  const response = await api.post<{ access_token: string }>("/auth/firebase-session", {
    id_token: idToken,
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
  const credential = await signInWithPopup(getFirebaseAuth(), provider);
  await completeFirebaseSignIn(credential.user);
}

export function getFirebaseAuthErrorMessage(error: unknown, fallback: string) {
  if (error instanceof FirebaseError) {
    const messages: Record<string, string> = {
      "auth/email-already-in-use": "An account already exists with this email address.",
      "auth/invalid-credential": "The email or password is incorrect.",
      "auth/weak-password": "Choose a password with at least 6 characters.",
      "auth/operation-not-allowed": "This sign-in method is not enabled in Firebase Authentication.",
      "auth/unauthorized-domain": "This domain is not authorized in Firebase Authentication.",
    };
    return messages[error.code] ?? fallback;
  }

  return error instanceof Error ? error.message : fallback;
}
