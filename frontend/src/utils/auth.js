// After login/registration, send the user to the right place:
// - if they arrived via a shared test link, finish that join
// - otherwise employers go to their dashboard, candidates to the home/practice page
export function goAfterAuth(navigate, user) {
  const pending = sessionStorage.getItem('pendingJoin')
  if (pending) {
    sessionStorage.removeItem('pendingJoin')
    navigate(`/join/${pending}`)
    return
  }
  navigate(user?.role === 'employer' ? '/employer' : '/')
}
