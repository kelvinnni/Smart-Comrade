import 'package:material_ui/material_ui.dart';

import 'app.dart';
import 'state/auth.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  final auth = AuthProvider();
  await auth.boot();
  runApp(buildStudentApplication(auth));
}
