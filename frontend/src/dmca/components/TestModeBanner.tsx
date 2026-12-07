import { useQuery } from "@tanstack/react-query"
import { FlaskConical } from "lucide-react"
import { googleStatusQueryOptions } from "@/queries/dmca/config.query"

/** An amber bar on every DMCA page while test mode is on (the backend's
 * TEST_EMAIL_REDIRECT_TO is set), so nobody thinks they're emailing real
 * recipients. It disappears once the setting is removed to go live. */
export function TestModeBanner() {
  const { data: google } = useQuery(googleStatusQueryOptions())
  if (!google?.test_email_redirect_to) return null

  return (
    <div className="flex items-start gap-3 rounded-lg border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900">
      <FlaskConical className="mt-0.5 size-4 shrink-0" />
      <p>
        <span className="font-medium">Test mode:</span> every email goes to{" "}
        <span className="font-medium">{google.test_email_redirect_to}</span>{" "}
        instead of the real recipient.
      </p>
    </div>
  )
}
