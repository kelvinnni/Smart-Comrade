import { Turnstile } from '@marsidev/react-turnstile';

export default function TurnstileWidget({ onSuccess }) {
  const siteKey = import.meta.env.VITE_TURNSTILE_SITE_KEY
  if (!siteKey) {
    return <p role="alert" className="my-4 text-sm text-error">Security verification is unavailable. Please contact support.</p>
  }
  return (
    <div className="flex justify-center my-4">
      <Turnstile
        siteKey={siteKey}
        options={{
          theme: 'light',
        }}
        onSuccess={(token) => onSuccess(token)}
      />
    </div>
  );
}
