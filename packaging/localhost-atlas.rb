# Homebrew formula for Localhost Atlas.
#
# Until a tap is published, install with:
#   brew install --formula ./packaging/localhost-atlas.rb
#
# The sha256 below is computed from the locally built 0.4.0 sdist.
# Re-verify it against the PyPI sdist after publishing, since archive
# bytes can differ between builds.
class LocalhostAtlas < Formula
  include Language::Python::Virtualenv

  desc "See everything running on your localhost in one map"
  homepage "https://github.com/Jani-shiv/localhost-atlas"
  url "https://files.pythonhosted.org/packages/source/l/localhost-atlas/localhost_atlas-0.4.0.tar.gz"
  sha256 "f1909de42c769e2af01209b2ef9bac7ab5ffb7a3a90d4f4d7ba15cbdd7945628"
  license "MIT"

  depends_on "python@3.12"

  def install
    virtualenv_install_with_resources
  end

  test do
    assert_match "Localhost Atlas", shell_output("#{bin}/atlas --help")
    system bin/"atlas", "doctor", "--json"
  end
end
