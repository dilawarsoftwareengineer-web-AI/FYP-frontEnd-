import { redirect } from "next/navigation";

/** Business discovery requires an account (API-15 is JWT-protected); send visitors to the investor page. */
export default function ExplorePage() {
  redirect("/for-investors");
}
