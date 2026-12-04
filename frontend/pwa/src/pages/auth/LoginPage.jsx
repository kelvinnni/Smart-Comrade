import { useState } from 'react';
import { useNavigate, useLocation, Link } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { useAuth } from '../../context/AuthContext';
import api from '../../services/api';
import toast from 'react-hot-toast';
import { ShieldCheck, Mail, Lock, KeyRound, RefreshCw, Terminal } from 'lucide-react';
import TurnstileWidget from '../../components/auth/TurnstileWidget';
import heroBg from '../../assets/images/jooust1.jpeg';
import studentsImage from '../../assets/images/student-studying.jpeg';

function landingPath(payload) {
  const destination = payload?.redirect_to || '';
  const isAdmin =
    ['super_admin', 'regional_admin'].some((role) => payload?.user?.role_codes?.includes(role)) ||
    destination.includes('super-admin');
  return isAdmin ? '/admin/dashboard' : '/app';
}

export default function LoginPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const { login } = useAuth();
  
  const [step, setStep] = useState('CREDENTIALS');
  const [isLoading, setIsLoading] = useState(false);
  const [isResending, setIsResending] = useState(false);
  
  const [tempToken, setTempToken] = useState('');
  const [setupToken, setSetupToken] = useState('');
  const [captchaToken, setCaptchaToken] = useState('');
  const [qrCode, setQrCode] = useState('');
  const [secret, setSecret] = useState('');

  // --- DEV ONLY STATE ---
  const [devOtp, setDevOtp] = useState(''); 

  const { register, handleSubmit, getValues, formState: { errors } } = useForm();

  const onSubmitCredentials = async (data, captchaOverride) => {
    setIsLoading(true);
    setDevOtp(''); // Reset dev OTP on new attempt
    try {
      const payload = { email: data.email, password: data.password };
      const challengeToken = typeof captchaOverride === 'string' ? captchaOverride : captchaToken;
      if (challengeToken) payload.captcha_token = challengeToken;

      const response = await api.post('/auth/login', payload);
      const resData = response.data;

      // Catch DEV OTP if returned by backend
      if (resData.dev_otp) {
        setDevOtp(resData.dev_otp);
      }

      if (response.status === 200) {
        const user = await login(resData.user, resData.access_token);
        toast.success(`Welcome back, ${resData.user.first_name}`);
        const fallback = landingPath({ ...resData, user });
        const from = location.state?.from;
        navigate(from && from.startsWith('/app') && fallback === '/app' ? from : fallback, { replace: true });
        return;
      } 
      
      if (response.status === 202) {
        if (resData.requires_captcha) {
          setStep('CAPTCHA');
          toast.error('Please complete the security check.');
        } 
        else if (resData.requires_admin_2fa_setup) {
          setSetupToken(resData.setup_token);
          initiate2FASetup(resData.setup_token);
        } 
        else if (resData.requires_2fa) {
          setTempToken(resData.temp_token);
          setStep('2FA_VERIFY');
          toast.success('Please enter your 2FA code.');
        }
        return;
      }

    } catch (error) {
      if (error.response) {
        const { status, data } = error.response;
        if (status === 403) toast.error(data.detail || 'Access denied.');
        else if (status === 423) toast.error(data.detail || 'Account locked.');
        else toast.error(data.detail || 'Login failed.');
      } else {
        const requestUrl = error.config?.url || '/auth/login'
        const apiOrigin = error.config?.baseURL || window.location.origin
        const endpoint = new URL(requestUrl, new URL(apiOrigin, window.location.href)).toString()
        const code = error.code || error.message || 'no HTTP response'
        console.error('Login transport failure', { endpoint, code, message: error.message })
        toast.error(`Could not reach login API (${code}). Request: ${endpoint}`)
      }
    } finally {
      setIsLoading(false);
    }
  };

  const initiate2FASetup = async (token) => {
    setIsLoading(true);
    try {
      const response = await api.post('/auth/2fa/setup', {}, {
        headers: { Authorization: `Bearer ${token}` }
      });
      setQrCode(response.data.qr_code_data_uri);
      setSecret(response.data.secret);
      setStep('2FA_SETUP');
      toast('Security setup required.', { icon: '⚠️' });
    } catch {
      toast.error('Failed to initiate 2FA setup.');
    } finally {
      setIsLoading(false);
    }
  };

  const verify2FASetup = async (data) => {
    setIsLoading(true);
    try {
      await api.post('/auth/2fa/verify-setup', { code: data.code }, {
        headers: { Authorization: `Bearer ${setupToken}` }
      });
      toast.success('2FA enabled! Please log in again.');
      setStep('CREDENTIALS'); 
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Invalid code.');
    } finally {
      setIsLoading(false);
    }
  };

  const verifyStandard2FA = async (data) => {
    setIsLoading(true);
    try {
      const response = await api.post('/auth/2fa/verify-login', {
        temp_token: tempToken,
        code: data.code
      });
      
      const resData = response.data;
      const user = await login(resData.user, resData.access_token);
      toast.success('Authentication successful.');
      const fallback = landingPath({ ...resData, user });
      const from = location.state?.from;
      navigate(from && from.startsWith('/app') && fallback === '/app' ? from : fallback, { replace: true });
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Invalid 2FA code.');
    } finally {
      setIsLoading(false);
    }
  };

  const handleResendCode = async () => {
    setIsResending(true);
    try {
      const response = await api.post('/auth/2fa/resend-challenge', {
        temp_token: tempToken
      });
      // Catch DEV OTP on resend
      if (response.data.dev_otp) {
        setDevOtp(response.data.dev_otp);
      }
      toast.success('A new code has been sent.');
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to resend code.');
    } finally {
      setIsResending(false);
    }
  };

  return (
    <div className="min-h-screen relative flex items-center justify-center bg-brand-teal-dark font-serif py-12 px-4 overflow-hidden">
      
      {/* Backgrounds */}
      <div className="absolute inset-0 z-0 opacity-20 bg-cover bg-center" style={{ backgroundImage: `url(${heroBg})` }} />
      <div className="hidden md:block absolute top-0 right-0 w-1/2 h-full z-0 bg-cover bg-center" style={{ backgroundImage: `url(${studentsImage})`, maskImage: 'linear-gradient(to left, black 20%, transparent 100%)', WebkitMaskImage: 'linear-gradient(to left, black 20%, transparent 100%)' }} />

      {/* Login Card */}
      <div className="relative z-10 max-w-md w-full bg-surface/95 backdrop-blur-sm p-8 rounded-2xl shadow-2xl border border-border">
        
        {/* --- DEV OTP BANNER --- */}
        {devOtp && (
          <div className="mb-6 bg-yellow-100 border-l-4 border-yellow-500 text-yellow-700 p-4 rounded-md shadow-sm flex items-start gap-3 animate-pulse">
            <Terminal size={20} className="mt-0.5" />
            <div>
              <p className="font-bold text-sm">Development Mode</p>
              <p className="text-xs">Your OTP code is: <strong className="text-lg tracking-widest">{devOtp}</strong></p>
            </div>
          </div>
        )}

        {/* Header */}
        <div className="text-center mb-8">
          <div className="w-16 h-16 bg-brand-teal/10 text-brand-teal rounded-full flex items-center justify-center mx-auto mb-4">
            <ShieldCheck size={32} />
          </div>
          <h2 className="text-3xl font-bold text-text-primary font-heading">Welcome Back</h2>
          <p className="text-text-secondary mt-2">Sign in to your Smart Comrade account</p>
        </div>

        {/* --- STEPS --- */}
        {step === 'CREDENTIALS' && (
          <form onSubmit={handleSubmit((data) => onSubmitCredentials(data))} className="space-y-5">
            <div>
              <label className="block text-sm font-bold text-text-primary mb-1">Email Address</label>
              <div className="relative">
                <Mail className="absolute left-3 top-3 text-text-secondary" size={20} />
                <input type="email" {...register("email", { required: "Email is required" })} className="w-full pl-10 pr-4 py-2 border border-border rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-teal bg-background" placeholder="you@example.com" />
              </div>
              {errors.email && <span className="text-error text-xs mt-1">{errors.email.message}</span>}
            </div>

            <div>
              <div className="flex justify-between items-center mb-1">
                <label className="block text-sm font-bold text-text-primary">Password</label>
                <Link to="/forgot-password" className="text-xs text-brand-teal hover:underline font-bold">Forgot password?</Link>
              </div>
              <div className="relative">
                <Lock className="absolute left-3 top-3 text-text-secondary" size={20} />
                <input type="password" {...register("password", { required: "Password is required" })} className="w-full pl-10 pr-4 py-2 border border-border rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-teal bg-background" placeholder="••••••••" />
              </div>
              {errors.password && <span className="text-error text-xs mt-1">{errors.password.message}</span>}
            </div>

            <button type="submit" disabled={isLoading} className="w-full bg-brand-teal text-white font-bold py-3 rounded-lg hover:bg-brand-teal-dark transition-colors disabled:opacity-70 mt-2">
              {isLoading ? 'Authenticating...' : 'Secure Sign In'}
            </button>

            <div className="text-center mt-6 pt-4 border-t border-border">
              <p className="text-sm text-text-secondary">Don't have an account? <Link to="/register" className="text-brand-teal font-bold hover:underline">Join Community</Link></p>
            </div>
          </form>
        )}

        {step === 'CAPTCHA' && (
          <div className="text-center">
            <p className="text-text-secondary mb-4">Please complete the security check to continue.</p>
            <TurnstileWidget onSuccess={(token) => { setCaptchaToken(token); const values = getValues(); onSubmitCredentials(values, token); }} />
            <button onClick={() => setStep('CREDENTIALS')} className="text-sm text-brand-teal mt-4 hover:underline">Go Back</button>
          </div>
        )}

        {step === '2FA_SETUP' && (
          <div className="text-center space-y-4">
            <div className="bg-warning/10 text-warning p-3 rounded-lg text-sm mb-4">Mandatory security setup required.</div>
            <p className="text-text-secondary text-sm">Scan this QR code with Google Authenticator.</p>
            {qrCode && <img src={qrCode} alt="2FA QR Code" className="mx-auto border-4 border-white shadow-sm rounded-lg" />}
            <p className="text-xs text-text-secondary">Manual code: <span className="font-mono font-bold text-text-primary">{secret}</span></p>
            
            <form onSubmit={handleSubmit(verify2FASetup)} className="mt-6">
              <label className="block text-sm font-bold text-text-primary mb-1">Enter 6-digit code</label>
              <input type="text" maxLength="6" {...register("code", { required: "Code is required" })} className="w-full px-4 py-2 text-center text-xl tracking-widest border border-border rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-teal bg-background" placeholder="000000" />
              {errors.code && <span className="text-error text-xs mt-1">{errors.code.message}</span>}
              <button type="submit" disabled={isLoading} className="w-full mt-4 bg-brand-teal text-white font-bold py-3 rounded-lg hover:bg-brand-teal-dark transition-colors">Verify & Enable 2FA</button>
            </form>
          </div>
        )}

        {step === '2FA_VERIFY' && (
          <div className="text-center space-y-4">
            <div className="w-16 h-16 bg-brand-teal/10 text-brand-teal rounded-full flex items-center justify-center mx-auto mb-4">
              <KeyRound size={28} />
            </div>
            <h3 className="text-xl font-bold text-text-primary font-heading">Two-Factor Authentication</h3>
            <p className="text-text-secondary text-sm">Enter the code from your authenticator app.</p>
            
            <form onSubmit={handleSubmit(verifyStandard2FA)} className="mt-6">
              <input type="text" maxLength="6" {...register("code", { required: "Code is required" })} className="w-full px-4 py-2 text-center text-xl tracking-widest border border-border rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-teal bg-background" placeholder="000000" />
              {errors.code && <span className="text-error text-xs mt-1">{errors.code.message}</span>}
              <button type="submit" disabled={isLoading} className="w-full mt-4 bg-brand-teal text-white font-bold py-3 rounded-lg hover:bg-brand-teal-dark transition-colors">Verify & Sign In</button>
            </form>

            <div className="mt-4 flex flex-col items-center gap-2">
              <button type="button" onClick={handleResendCode} disabled={isResending} className="flex items-center gap-2 text-sm text-brand-teal hover:underline font-bold disabled:opacity-50">
                <RefreshCw size={14} className={isResending ? "animate-spin" : ""} />
                {isResending ? 'Sending new code...' : 'Resend Code'}
              </button>
              <button onClick={() => setStep('CREDENTIALS')} className="text-sm text-text-secondary hover:underline mt-2">Cancel</button>
            </div>
          </div>
        )}

      </div>
    </div>
  );
}
