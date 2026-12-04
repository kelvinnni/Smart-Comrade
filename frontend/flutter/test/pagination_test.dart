import 'package:flutter_test/flutter_test.dart';
import 'package:smart_comrade/core/network/paginated_response.dart';

void main() {
  test('normalizes a backend page envelope without inventing records', () {
    final page = ApiPage.decode({
      'items': [
        {'id': 'unit-1'},
      ],
      'total': 8,
      'next_cursor': 'cursor-2',
    }, (row) => row);

    expect(page.items.single['id'], 'unit-1');
    expect(page.total, 8);
    expect(page.nextCursor, 'cursor-2');
  });

  test('malformed envelopes return an empty page', () {
    final page = ApiPage.decode('no records', (row) => row);

    expect(page.items, isEmpty);
    expect(page.total, isNull);
  });
}
