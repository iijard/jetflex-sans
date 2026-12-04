Name:           jetflex-sans-fonts
Version:        0.4
Release:        1%{?dist}
Summary:        Proportional font with a terminal look
License:        OFL-1.1
URL:            https://github.com/iijard/jetflex-sans
Source0:        %{url}/releases/download/v%{version}/JetFlexSans-%{version}.zip
BuildArch:      noarch
BuildRequires:  unzip

%description
JetFlex Sans: a proportional font with JetBrains Mono letter shapes. Five weights with italics.

%prep
%setup -q -c -n jfs
%build
%install
install -d %{buildroot}%{_datadir}/fonts/jetflex-sans
install -m 0644 JetFlexSans-%{version}/ttf/*.ttf %{buildroot}%{_datadir}/fonts/jetflex-sans/
install -Dm 0644 JetFlexSans-%{version}/OFL.txt %{buildroot}%{_datadir}/licenses/%{name}/OFL.txt

%files
%license %{_datadir}/licenses/%{name}/OFL.txt
%{_datadir}/fonts/jetflex-sans/
