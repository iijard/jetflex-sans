# Homebrew cask template for a personal tap (replace iijard and sha256 after the first release).
cask "font-jetflex-sans" do
  version "0.5"
  sha256 "e9cb9a392f66706bc9812f0d2e60a1bfc8f2e6d61fb221e98f9d66bfa0958e70"

  url "https://github.com/iijard/jetflex-sans/releases/download/v#{version}/JetFlexSans-#{version}.zip"
  name "JetFlex Sans"
  desc "Proportional font with a terminal look"
  homepage "https://github.com/iijard/jetflex-sans"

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
