import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'branding_service.dart';

final brandingSnapshotProvider = FutureProvider<Map<String, dynamic>?>(
  (ref) => BrandingService.load(),
);
