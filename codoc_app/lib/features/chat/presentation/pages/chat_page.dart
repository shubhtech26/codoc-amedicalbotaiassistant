import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../providers/chat_controller.dart';
import '../widgets/message_bubble.dart';

class ChatPage extends ConsumerWidget {
  const ChatPage({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final state = ref.watch(chatControllerProvider);

    return Scaffold(
      appBar: AppBar(title: const Text('Medical Assistant')),
      body: Column(
        children: [
          Expanded(
            child: ListView.builder(
              reverse: true,
              padding: const EdgeInsets.all(12),
              itemCount: state.messages.length,
              itemBuilder: (_, i) => MessageBubble(message: state.messages[i]),
            ),
          ),
          SafeArea(
            child: Row(
              children: [
                Expanded(
                  child: TextField(
                    controller: ref.read(chatControllerProvider.notifier).textController,
                    decoration: const InputDecoration(
                      hintText: 'Describe your symptoms...',
                      contentPadding: EdgeInsets.all(12),
                    ),
                    onSubmitted: (_) => ref.read(chatControllerProvider.notifier).send(),
                  ),
                ),
                IconButton(
                  icon: const Icon(Icons.send),
                  onPressed: () => ref.read(chatControllerProvider.notifier).send(),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}



