import React, { Component, ErrorInfo, ReactNode } from 'react';

interface Props {
  children: ReactNode;
  fallback?: ReactNode;
}

interface State {
  hasError: boolean;
  error: Error | null;
}

/**
 * Error Boundary to prevent white-screen crashes. Catches render errors in children.
 * Displays a fallback UI and logs error details to the console for debugging.
 */
export default class ErrorBoundary extends Component<Props, State> {
  constructor(props: Props) {
    super(props);
    this.state = { hasError: false, error: null };
  }

  static getDerivedStateFromError(error: Error): State {
    // Called before re-render; update state so next render shows fallback UI
    return { hasError: true, error };
  }

  componentDidCatch(error: Error, errorInfo: ErrorInfo): void {
    console.error('ErrorBoundary caught:', error, errorInfo);
  }

  render(): ReactNode {
    if (this.state.hasError && this.state.error) {
      if (this.props.fallback) return this.props.fallback;
      return (
        <div className="grid min-h-screen place-content-center justify-items-center gap-4 p-6 text-center" role="alert">
          <h1 className="font-page text-2xl font-semibold">The page stopped working.</h1>
          <button type="button" onClick={() => window.location.reload()} className="button">
            Load it again
          </button>
        </div>
      );
    }
    return this.props.children;
  }
}
