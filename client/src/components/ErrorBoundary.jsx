import { Component } from 'react'

export default class ErrorBoundary extends Component {
  constructor(props) {
    super(props)
    this.state = { hasError: false, error: null }
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, error }
  }

  componentDidCatch(error, info) {
    console.error('ExploreBD UI error:', error, info)
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="mx-auto mt-24 max-w-xl rounded-3xl border border-[color:var(--glass-border)] bg-[color:var(--glass)] p-8 text-center backdrop-blur-xl">
          <h1 className="text-xl font-semibold text-[color:var(--text)]">Something went wrong</h1>
          <p className="mt-2 text-sm text-[color:var(--text-muted)]">Please refresh the page. If the problem continues, try again later.</p>
          <button
            type="button"
            onClick={() => window.location.reload()}
            className="mt-4 rounded-2xl bg-emerald-500 px-4 py-2 text-sm font-semibold text-white"
          >
            Refresh
          </button>
        </div>
      )
    }
    return this.props.children
  }
}
