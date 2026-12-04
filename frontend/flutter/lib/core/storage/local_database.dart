import 'dart:convert';

import 'package:path/path.dart' as path;
import 'package:sqflite/sqflite.dart';

/// Small versioned SQLite store for explicitly cacheable offline snapshots.
/// Authentication tokens never belong in this database.
class LocalDatabase {
  LocalDatabase._();

  static final LocalDatabase instance = LocalDatabase._();
  static const _databaseName = 'smart_comrade_student.db';
  static const _databaseVersion = 1;
  Database? _database;

  Future<Database> get database async {
    final current = _database;
    if (current != null && current.isOpen) return current;
    final root = await getDatabasesPath();
    _database = await openDatabase(
      path.join(root, _databaseName),
      version: _databaseVersion,
      onCreate: (db, version) async {
        await db.execute('''
          CREATE TABLE offline_snapshots (
            cache_key TEXT PRIMARY KEY,
            payload TEXT NOT NULL,
            stored_at INTEGER NOT NULL
          )
        ''');
      },
    );
    return _database!;
  }

  Future<void> close() async {
    await _database?.close();
    _database = null;
  }

  Future<void> writeSnapshot(String key, Object payload) async {
    final db = await database;
    await db.insert('offline_snapshots', {
      'cache_key': key,
      'payload': jsonEncode(payload),
      'stored_at': DateTime.now().millisecondsSinceEpoch,
    }, conflictAlgorithm: ConflictAlgorithm.replace);
  }

  Future<dynamic> readSnapshot(
    String key, {
    Duration maxAge = const Duration(days: 7),
  }) async {
    final db = await database;
    final rows = await db.query(
      'offline_snapshots',
      columns: const ['payload', 'stored_at'],
      where: 'cache_key = ?',
      whereArgs: [key],
      limit: 1,
    );
    if (rows.isEmpty) return null;
    final storedAt = DateTime.fromMillisecondsSinceEpoch(
      rows.first['stored_at']! as int,
    );
    if (DateTime.now().difference(storedAt) > maxAge) {
      await removeSnapshot(key);
      return null;
    }
    try {
      return jsonDecode(rows.first['payload']! as String);
    } on FormatException {
      await removeSnapshot(key);
      return null;
    }
  }

  Future<void> removeSnapshot(String key) async {
    final db = await database;
    await db.delete(
      'offline_snapshots',
      where: 'cache_key = ?',
      whereArgs: [key],
    );
  }
}
