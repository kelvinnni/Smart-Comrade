class BrandingDecision {
  const BrandingDecision({
    required this.name,
    required this.logoUrl,
    required this.usesInstitution,
    required this.verificationPending,
  });

  final String name;
  final String? logoUrl;
  final bool usesInstitution;
  final bool verificationPending;

  static const fallbackName = 'N.O.U. Digital Systems';

  static BrandingDecision resolve({
    required String enteredEmail,
    required Map<String, dynamic>? savedProfile,
  }) {
    final savedEmail = savedProfile?['email'];
    final name = savedProfile?['name'];
    final logoUrl = savedProfile?['logo_url'];
    final matchesAccount =
        enteredEmail.trim().isNotEmpty &&
        savedEmail is String &&
        enteredEmail.trim().toLowerCase() == savedEmail.trim().toLowerCase();
    final hasOfficialLogo = logoUrl is String && logoUrl.trim().isNotEmpty;
    final usesInstitution =
        matchesAccount &&
        name is String &&
        name.trim().isNotEmpty &&
        hasOfficialLogo;
    return BrandingDecision(
      name: usesInstitution ? name.trim() : fallbackName,
      logoUrl: usesInstitution ? logoUrl.trim() : null,
      usesInstitution: usesInstitution,
      verificationPending:
          usesInstitution &&
          savedProfile?['registration_number_verified'] != true,
    );
  }
}
