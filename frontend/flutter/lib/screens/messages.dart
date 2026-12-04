import 'package:material_ui/material_ui.dart';

import '../core/routing/smart_navigator.dart';

import '../core/api.dart';
import '../core/routes.dart';
import '../widgets/ui.dart';

class InboxScreen extends StatefulWidget {
  const InboxScreen({super.key});

  @override
  State<InboxScreen> createState() => _InboxScreenState();
}

class _InboxScreenState extends State<InboxScreen> {
  late Future<List<Map<String, dynamic>>> _future;

  @override
  void initState() {
    super.initState();
    _future = _load();
  }

  Future<List<Map<String, dynamic>>> _load() async {
    try {
      return ApiClient.asList(await ApiClient.instance.get('/conversations'));
    } on ApiException {
      return const [];
    }
  }

  @override
  Widget build(BuildContext context) {
    return SmartPage(
      title: 'Messages',
      subtitle: 'Your academic conversations',
      child: FutureBuilder<List<Map<String, dynamic>>>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const LoadingView();
          }
          final rows = snapshot.data ?? const [];
          if (rows.isEmpty) {
            return const EmptyState(
              icon: Icons.mail_outline,
              title: 'No conversations',
              message: 'Messages with your groups, units and authorized contacts will appear here.',
            );
          }
          return ListView.separated(
            padding: const EdgeInsets.fromLTRB(18, 8, 18, 30),
            itemCount: rows.length,
            separatorBuilder: (_, _) => const Divider(),
            itemBuilder: (context, index) => ListRow(
              title: pick(rows[index], [
                'title',
                'name',
                'other_user_name',
              ], 'Conversation'),
              subtitle: pick(rows[index], [
                'last_message',
                'preview',
                'description',
              ]),
              meta: timeAgo(
                rows[index]['last_message_at'] ??
                    rows[index]['updated_at'] ??
                    rows[index]['created_at'],
              ),
              icon: Icons.chat_bubble_outline,
              onTap: () => SmartNavigator.pushNamed(
                context,
                Routes.conversation,
                arguments: rows[index],
              ),
            ),
          );
        },
      ),
    );
  }
}

class ConversationScreen extends StatefulWidget {
  const ConversationScreen({super.key, required this.conversation});

  final Map<String, dynamic> conversation;

  @override
  State<ConversationScreen> createState() => _ConversationScreenState();
}

class _ConversationScreenState extends State<ConversationScreen> {
  final _message = TextEditingController();
  late Future<List<Map<String, dynamic>>> _future;
  bool _busy = false;

  String get _id => pick(widget.conversation, ['id', 'conversation_id']);

  @override
  void initState() {
    super.initState();
    _future = _load();
  }

  @override
  void dispose() {
    _message.dispose();
    super.dispose();
  }

  Future<List<Map<String, dynamic>>> _load() async {
    if (_id.isEmpty) return const [];
    try {
      return ApiClient.asList(
        await ApiClient.instance.get('/conversations/$_id/messages'),
      );
    } on ApiException {
      return const [];
    }
  }

  Future<void> _send() async {
    final body = _message.text.trim();
    if (body.isEmpty || _id.isEmpty) return;
    setState(() => _busy = true);
    try {
      await ApiClient.instance.post(
        '/conversations/$_id/messages',
        body: {'content': body},
      );
      _message.clear();
      setState(() => _future = _load());
    } on ApiException catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text(error.message)));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return SmartPage(
      title: pick(widget.conversation, [
        'title',
        'name',
        'other_user_name',
      ], 'Conversation'),
      subtitle: pick(widget.conversation, [
        'context',
        'scope',
        'conversation_type',
      ]),
      child: Column(
        children: [
          Expanded(
            child: FutureBuilder<List<Map<String, dynamic>>>(
              future: _future,
              builder: (context, snapshot) {
                if (snapshot.connectionState == ConnectionState.waiting) {
                  return const LoadingView();
                }
                final rows = snapshot.data ?? const [];
                if (rows.isEmpty) {
                  return const EmptyState(
                    icon: Icons.chat_bubble_outline,
                    title: 'No messages yet',
                    message: 'Start the conversation below.',
                  );
                }
                return ListView(
                  padding: const EdgeInsets.fromLTRB(18, 8, 18, 12),
                  children: [
                    for (final row in rows)
                      Padding(
                        padding: const EdgeInsets.symmetric(vertical: 9),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              pick(row, [
                                'sender_name',
                                'author_name',
                              ], 'Member'),
                              style: Theme.of(context).textTheme.labelMedium,
                            ),
                            const SizedBox(height: 2),
                            Text(
                              pick(row, ['content', 'body', 'message']),
                              style: Theme.of(context).textTheme.bodyLarge,
                            ),
                            const SizedBox(height: 3),
                            Text(
                              timeAgo(row['created_at']),
                              style: Theme.of(context).textTheme.bodySmall,
                            ),
                          ],
                        ),
                      ),
                  ],
                );
              },
            ),
          ),
          SafeArea(
            top: false,
            child: Padding(
              padding: const EdgeInsets.fromLTRB(18, 8, 18, 12),
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.end,
                children: [
                  Expanded(
                    child: TextField(
                      controller: _message,
                      minLines: 1,
                      maxLines: 4,
                      decoration: const InputDecoration(
                        hintText: 'Write a message…',
                      ),
                    ),
                  ),
                  const SizedBox(width: 8),
                  IconButton(
                    onPressed: _busy ? null : _send,
                    icon: const Icon(Icons.send_outlined),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}
