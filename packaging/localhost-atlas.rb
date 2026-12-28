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
  sha256 "ece5a74d58583094f1adb8412d03a901d6ef99f99c569d9a80ed10e8731f524c"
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
