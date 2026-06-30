import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Eye, EyeOff, BrainCircuit, Loader2, User, Briefcase } from 'lucide-react'
import toast from 'react-hot-toast'
import { authApi } from '../api/auth'
import { useAuthStore } from '../store/authStore'
import { goAfterAuth } from '../utils/auth'

const schema = z.object({
  full_name: z.string().min(2, 'Full name must be at least 2 characters'),
  email: z.string().email('Invalid email address'),
  password: z
    .string()
    .min(8, 'Password must be at least 8 characters')
    .regex(/[A-Z]/, 'Must contain an uppercase letter')
    .regex(/[0-9]/, 'Must contain a number'),
  confirm_password: z.string(),
}).refine((d) => d.password === d.confirm_password, {
  message: "Passwords don't match",
  path: ['confirm_password'],
})

const ROLES = [
  { value: 'candidate', label: 'Candidate', icon: User, hint: 'Practice & take interviews' },
  { value: 'employer',  label: 'Employer',  icon: Briefcase, hint: 'Create & review tests' },
]

export default function RegisterPage() {
  const navigate = useNavigate()
  const loginStore = useAuthStore((s) => s.login)
  const [showPw, setShowPw] = useState(false)
  const [role, setRole] = useState('candidate')

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm({ resolver: zodResolver(schema) })

  const onSubmit = async ({ confirm_password, ...data }) => {
    try {
      const res = await authApi.register({ ...data, role })
      const { user, access_token, refresh_token } = res.data
      loginStore(user, access_token, refresh_token)
      toast.success('Account created! Welcome to InterviewPrep.')
      goAfterAuth(navigate, user)
    } catch (err) {
      const detail = err.response?.data?.detail
      toast.error(typeof detail === 'string' ? detail : 'Registration failed')
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center p-6 bg-gray-50">
      <div className="w-full max-w-sm">
        <div className="flex items-center gap-2 mb-8">
          <div className="w-8 h-8 rounded-lg bg-brand-600 flex items-center justify-center">
            <BrainCircuit className="w-4 h-4 text-white" />
          </div>
          <span className="font-semibold text-gray-900">InterviewPrep</span>
        </div>

        <div className="card p-8">
          <h2 className="text-xl font-bold text-gray-900 mb-1">Create your account</h2>
          <p className="text-sm text-gray-500 mb-6">
            Already have one?{' '}
            <Link to="/login" className="text-brand-600 font-medium hover:underline">
              Sign in
            </Link>
          </p>

          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
            <div>
              <label className="label">I am a…</label>
              <div className="grid grid-cols-2 gap-2 mt-1">
                {ROLES.map((r) => {
                  const Icon = r.icon
                  const active = role === r.value
                  return (
                    <button
                      key={r.value}
                      type="button"
                      onClick={() => setRole(r.value)}
                      className={`flex flex-col items-start gap-1 p-3 rounded-lg border text-left transition-colors ${
                        active ? 'bg-brand-50 border-brand-300' : 'bg-white border-gray-200 hover:border-brand-300'
                      }`}
                    >
                      <Icon className={`w-4 h-4 ${active ? 'text-brand-600' : 'text-gray-400'}`} />
                      <span className="text-sm font-medium text-gray-800">{r.label}</span>
                      <span className="text-[11px] text-gray-400">{r.hint}</span>
                    </button>
                  )
                })}
              </div>
            </div>

            <div>
              <label className="label">Full name</label>
              <input {...register('full_name')} className="input" placeholder="Ada Lovelace" />
              {errors.full_name && <p className="error-text">{errors.full_name.message}</p>}
            </div>

            <div>
              <label className="label">Email</label>
              <input {...register('email')} type="email" className="input" placeholder="you@example.com" />
              {errors.email && <p className="error-text">{errors.email.message}</p>}
            </div>

            <div>
              <label className="label">Password</label>
              <div className="relative">
                <input
                  {...register('password')}
                  type={showPw ? 'text' : 'password'}
                  className="input pr-10"
                  placeholder="Min 8 chars, 1 upper, 1 number"
                />
                <button type="button" onClick={() => setShowPw(!showPw)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600">
                  {showPw ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
              {errors.password && <p className="error-text">{errors.password.message}</p>}
            </div>

            <div>
              <label className="label">Confirm password</label>
              <input
                {...register('confirm_password')}
                type="password"
                className="input"
                placeholder="••••••••"
              />
              {errors.confirm_password && (
                <p className="error-text">{errors.confirm_password.message}</p>
              )}
            </div>

            <button type="submit" disabled={isSubmitting} className="btn-primary w-full justify-center py-2.5 mt-2">
              {isSubmitting ? <Loader2 className="w-4 h-4 animate-spin" /> : 'Create account'}
            </button>
          </form>

          <p className="text-xs text-gray-400 text-center mt-4">
            By signing up you agree to our Terms of Service.
          </p>
        </div>
      </div>
    </div>
  )
}
