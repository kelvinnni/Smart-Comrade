class ApiPage<T> {
  const ApiPage({required this.items, this.total, this.nextCursor});

  final List<T> items;
  final int? total;
  final String? nextCursor;

  factory ApiPage.decode(
    dynamic payload,
    T Function(Map<String, dynamic>) decodeItem,
  ) {
    if (payload is! Map) {
      return ApiPage<T>(items: const []);
    }
    final rows = payload['items'] ?? payload['results'] ?? payload['data'];
    final items = rows is List
        ? rows
              .whereType<Map>()
              .map((row) => decodeItem(Map<String, dynamic>.from(row)))
              .toList()
        : <T>[];
    final totalValue = payload['total'] ?? payload['count'];
    final total = totalValue is num
        ? totalValue.toInt()
        : int.tryParse('$totalValue');
    final cursorValue = payload['next_cursor'] ?? payload['next'];
    return ApiPage<T>(
      items: items,
      total: total,
      nextCursor: cursorValue is String && cursorValue.isNotEmpty
          ? cursorValue
          : null,
    );
  }
}
