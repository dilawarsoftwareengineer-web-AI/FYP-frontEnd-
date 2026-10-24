import Link from "next/link";

export function MarketingFooter() {
  return (
    <footer className="bg-deep-navy text-white">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-8">
          <div>
            <div className="flex items-center gap-2 mb-4">
              <div className="w-8 h-8 rounded-lg bg-primary-emerald flex items-center justify-center">
                <span className="text-white font-bold text-lg">V</span>
              </div>
              <span className="text-xl font-semibold">Venture Bridge</span>
            </div>
            <p className="text-sm text-gray-400">
              Connecting ambitious businesses with the right investors through
              verified profiles and intelligent matching.
            </p>
          </div>

          <div>
            <h3 className="font-semibold mb-4">Platform</h3>
            <ul className="space-y-2 text-sm text-gray-400">
              <li>
                <Link href="/how-it-works" className="hover:text-white transition-colors">
                  How It Works
                </Link>
              </li>
              <li>
                <Link href="/explore" className="hover:text-white transition-colors">
                  Explore Businesses
                </Link>
              </li>
              <li>
                <Link href="/login" className="hover:text-white transition-colors">
                  Login
                </Link>
              </li>
              <li>
                <Link href="/register" className="hover:text-white transition-colors">
                  Create Account
                </Link>
              </li>
            </ul>
          </div>

          <div>
            <h3 className="font-semibold mb-4">For Businesses</h3>
            <ul className="space-y-2 text-sm text-gray-400">
              <li>Document Verification</li>
              <li>Trust Score</li>
              <li>Investor Matching</li>
              <li>Funding Analytics</li>
            </ul>
          </div>

          <div>
            <h3 className="font-semibold mb-4">For Investors</h3>
            <ul className="space-y-2 text-sm text-gray-400">
              <li>Verified Businesses</li>
              <li>AI Recommendations</li>
              <li>Tier Rankings</li>
              <li>Predictive Analytics</li>
            </ul>
          </div>
        </div>

        <div className="border-t border-gray-800 mt-8 pt-8 text-center text-sm text-gray-400">
          <p>© 2024 Venture Bridge an investment platform.</p>
        </div>
      </div>
    </footer>
  );
}
