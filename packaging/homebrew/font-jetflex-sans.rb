# Homebrew cask template for a personal tap (replace OWNER and sha256 after the first release).
cask "font-jetflex-sans" do
  version "0.4"
  sha256 "REPLACE_WITH_SHA256_OF_ZIP"

  url "https://github.com/OWNER/jetflex-sans/releases/download/v#{version}/JetFlexSans-#{version}.zip"
  name "JetFlex Sans"
  desc "Proportional font with a terminal look"
  homepage "https://github.com/OWNER/jetflex-sans"

  font "JetFlexSans-#{version}/ttf/JetFlexSans-Light.ttf"
  font "JetFlexSans-#{version}/ttf/JetFlexSans-LightItalic.ttf"
  font "JetFlexSans-#{version}/ttf/JetFlexSans-Regular.ttf"
  font "JetFlexSans-#{version}/ttf/JetFlexSans-Italic.ttf"
  font "JetFlexSans-#{version}/ttf/JetFlexSans-Medium.ttf"
  font "JetFlexSans-#{version}/ttf/JetFlexSans-MediumItalic.ttf"
  font "JetFlexSans-#{version}/ttf/JetFlexSans-SemiBold.ttf"
  font "JetFlexSans-#{version}/ttf/JetFlexSans-SemiBoldItalic.ttf"
  font "JetFlexSans-#{version}/ttf/JetFlexSans-Bold.ttf"
  font "JetFlexSans-#{version}/ttf/JetFlexSans-BoldItalic.ttf"
end
