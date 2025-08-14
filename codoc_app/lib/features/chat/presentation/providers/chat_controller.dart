import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../../data/models/message.dart';

final chatControllerProvider = StateNotifierProvider<ChatController, ChatState>(
  (ref) => ChatController(ref),
);

class ChatState {
  final List<Message> messages;
  const ChatState({this.messages = const []});
}

class ChatController extends StateNotifier<ChatState> {
  final Ref ref;
  final TextEditingController textController = TextEditingController();

  ChatController(this.ref) : super(const ChatState());

  Future<void> send() async {
    final text = textController.text.trim();
    if (text.isEmpty) return;
    textController.clear();

    final userMsg = Message.author(text, isUser: true);
    state = ChatState(messages: [userMsg, ...state.messages]);

    await Future.delayed(const Duration(milliseconds: 600));
    final botMsg = Message.author('Thanks. I’m analyzing your symptoms...', isUser: false);
    state = ChatState(messages: [botMsg, ...state.messages]);
  }

  @override
  void dispose() {
    textController.dispose();
    super.dispose();
  }
}



