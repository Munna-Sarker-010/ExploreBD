import { useState, useEffect } from 'react'
import { createPortal } from 'react-dom'
import { useAuth } from '../../state/auth/AuthProvider.jsx'
import ConfirmDialog from '../ConfirmDialog.jsx'
import { User, X, LogOut, Trash2, Save } from 'lucide-react'

export default function ProfilePopover() {
  const { user, signOutUser, updateProfile, deleteProfile } = useAuth()
  const [isOpen, setIsOpen] = useState(false)
  const [name, setName] = useState(user?.displayName || '')
  const [bio, setBio] = useState(user?.bio || '')
  const [saving, setSaving] = useState(false)
  const [deleting, setDeleting] = useState(false)
  const [confirmDelete, setConfirmDelete] = useState(false)
  const [error, setError] = useState(null)
  const [success, setSuccess] = useState(null)

  useEffect(() => {
    if (isOpen) {
      setName(user?.displayName || '')
      setBio(user?.bio || '')
      setError(null)
      setSuccess(null)
      setConfirmDelete(false)
    }
  }, [isOpen, user])

  // Close on Escape. When the delete confirm box is open, Escape belongs to it.
  useEffect(() => {
    if (!isOpen) return undefined
    const handleKey = (e) => {
      if (e.key === 'Escape' && !confirmDelete) setIsOpen(false)
    }
    window.addEventListener('keydown', handleKey)
    return () => window.removeEventListener('keydown', handleKey)
  }, [isOpen, confirmDelete])

  async function handleSave() {
    setError(null)
    setSuccess(null)
    setSaving(true)
    try {
      await updateProfile({ fullName: name.trim(), bio: bio.trim() })
      setSuccess('Profile saved')
    } catch (err) {
      setError(err?.response?.data?.detail || err?.message || 'Unable to save profile')
    } finally {
      setSaving(false)
    }
  }

  async function handleDelete() {
    setConfirmDelete(false)
    setDeleting(true)
    setError(null)
    try {
      await deleteProfile()
      setIsOpen(false)
    } catch (err) {
      setError(err?.response?.data?.detail || err?.message || 'Unable to delete profile')
    } finally {
      setDeleting(false)
    }
  }

  function handleLogout() {
    signOutUser()
    setIsOpen(false)
  }

  return (
    <div className="relative">
      <button
        type="button"
        onClick={() => setIsOpen(true)}
        className="flex items-center gap-2 rounded-full sm:rounded-2xl bg-[color:var(--glass)] p-1 sm:px-3 sm:py-2 text-sm text-[color:var(--text)] ring-1 ring-[color:var(--glass-border)] transition hover:bg-[color:var(--glass-hover)]"
      >
        {user?.photoURL ? (
          <img
            src={user.photoURL}
            alt={user.displayName}
            className="h-7 w-7 sm:h-6 sm:w-6 rounded-full object-cover"
          />
        ) : (
          <div className="h-7 w-7 sm:h-6 sm:w-6 rounded-full bg-gradient-to-r from-emerald-500 to-green-600 flex items-center justify-center">
            <User size={16} className="text-white" />
          </div>
        )}
        <span className="hidden sm:block truncate max-w-[8rem]">{user?.displayName}</span>
      </button>

      {isOpen && createPortal(
        <div
          className="fixed inset-0 z-[140] flex items-center justify-center overflow-y-auto bg-black/60 p-4 backdrop-blur-sm"
          onMouseDown={(e) => {
            if (e.target === e.currentTarget && !confirmDelete) setIsOpen(false)
          }}
          role="dialog"
          aria-modal="true"
          aria-label="My Profile"
        >
          <div className="my-auto max-h-[92vh] w-full max-w-md overflow-y-auto rounded-3xl border border-[color:var(--glass-border)] bg-[color:var(--bg-1)] p-6 shadow-2xl">
            <div className="flex justify-end">
              <button
                type="button"
                onClick={() => setIsOpen(false)}
                disabled={deleting}
                className="grid h-9 w-9 place-items-center rounded-xl bg-[color:var(--glass)] text-[color:var(--text-muted)] ring-1 ring-[color:var(--glass-border)] transition hover:bg-[color:var(--glass-hover)] hover:text-[color:var(--text)] disabled:opacity-50"
                aria-label="Close"
              >
                <X size={18} />
              </button>
            </div>

            {/* Avatar, centered at the top */}
            <div className="-mt-4 flex flex-col items-center text-center">
              {user?.photoURL ? (
                <img
                  src={user.photoURL}
                  alt={user.displayName}
                  className="h-24 w-24 rounded-full object-cover ring-4 ring-[color:var(--glass-border)]"
                />
              ) : (
                <div className="flex h-24 w-24 items-center justify-center rounded-full bg-gradient-to-br from-emerald-500 to-green-600 ring-4 ring-[color:var(--glass-border)]">
                  <User size={40} className="text-white" />
                </div>
              )}
              <div className="mt-2 text-xs text-[color:var(--text-muted)]">
                Profile picture is view-only
              </div>
              <h2 className="mt-2 text-lg font-extrabold text-[color:var(--text)]">My Profile</h2>
            </div>

            <div className="mt-5 space-y-4">
              <div>
                <label htmlFor="profile-name" className="mb-2 block text-left text-sm font-semibold text-[color:var(--text-soft)]">
                  Name
                </label>
                <input
                  id="profile-name"
                  type="text"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  className="w-full rounded-xl border border-[color:var(--glass-border)] bg-[color:var(--glass)] px-4 py-3 text-center text-[color:var(--text)] transition-all focus:outline-none focus:ring-2 focus:ring-emerald-400"
                />
              </div>

              <div>
                <div className="mb-2 text-left text-sm font-semibold text-[color:var(--text-soft)]">Email</div>
                <input
                  type="email"
                  value={user?.email || ''}
                  readOnly
                  aria-readonly="true"
                  tabIndex={-1}
                  className="w-full cursor-default rounded-xl border border-[color:var(--glass-border)] bg-[color:var(--glass)] px-4 py-3 text-center text-sm text-[color:var(--text-muted)] opacity-60 focus:outline-none"
                />
                <div className="mt-1 text-left text-[11px] text-[color:var(--text-muted)]">
                  Email cannot be changed.
                </div>
              </div>

              <div>
                <label htmlFor="profile-bio" className="mb-2 block text-left text-sm font-semibold text-[color:var(--text-soft)]">
                  Short Bio (optional)
                </label>
                <textarea
                  id="profile-bio"
                  value={bio}
                  onChange={(e) => setBio(e.target.value)}
                  rows={3}
                  maxLength={200}
                  className="w-full resize-none rounded-xl border border-[color:var(--glass-border)] bg-[color:var(--glass)] px-4 py-3 text-[color:var(--text)] transition-all focus:outline-none focus:ring-2 focus:ring-emerald-400"
                  placeholder="Tell us a bit about yourself"
                />
              </div>

              {error && (
                <div className="rounded-xl bg-rose-500/10 px-3 py-2 text-xs text-rose-500">{error}</div>
              )}
              {success && (
                <div className="rounded-xl bg-emerald-500/10 px-3 py-2 text-xs text-emerald-500">{success}</div>
              )}

              <div className="flex flex-col gap-2 sm:flex-row">
                <button
                  type="button"
                  onClick={handleSave}
                  disabled={saving || deleting}
                  className="inline-flex flex-1 items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-emerald-500 to-green-600 px-4 py-2.5 text-sm font-bold text-white shadow-md transition hover:brightness-110 disabled:opacity-50"
                >
                  <Save size={16} /> {saving ? 'Saving...' : 'Save Changes'}
                </button>
                <button
                  type="button"
                  onClick={() => setConfirmDelete(true)}
                  disabled={saving || deleting}
                  className="inline-flex items-center justify-center gap-2 rounded-xl bg-rose-600/10 px-4 py-2.5 text-sm font-semibold text-rose-500 ring-1 ring-rose-500/30 transition hover:bg-rose-600/20 disabled:opacity-50"
                >
                  <Trash2 size={16} /> {deleting ? 'Deleting...' : 'Delete Account'}
                </button>
              </div>

              <button
                type="button"
                onClick={handleLogout}
                disabled={deleting}
                className="flex w-full items-center justify-center gap-2 rounded-xl bg-[color:var(--glass)] px-4 py-2.5 text-sm font-semibold text-[color:var(--text-soft)] ring-1 ring-[color:var(--glass-border)] transition hover:bg-[color:var(--glass-hover)] disabled:opacity-50"
              >
                <LogOut size={16} /> Log Out
              </button>
            </div>
          </div>
        </div>,
        document.body,
      )}

      {createPortal(
        <ConfirmDialog
          open={confirmDelete}
          title="Delete your account?"
          message="This deletes your profile and all saved trips. This cannot be undone."
          confirmLabel="Delete Account"
          cancelLabel="Cancel"
          danger
          onConfirm={handleDelete}
          onCancel={() => setConfirmDelete(false)}
        />,
        document.body,
      )}
    </div>
  )
}
