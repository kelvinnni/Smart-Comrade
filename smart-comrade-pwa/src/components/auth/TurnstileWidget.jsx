import { Turnstile } from '@marsidev/react-turnstile';

export default function TurnstileWidget({ onSuccess }) {
  return (
    <div className="flex justify-center my-4">
      <Turnstile
        siteKey={import.meta.env.VITE_TURNSTILE_SITE_KEY}
        options={{
          theme: 'light',
        }}
        onSuccess={(token) => onSuccess(token)}
      />
    </div>
  );
}