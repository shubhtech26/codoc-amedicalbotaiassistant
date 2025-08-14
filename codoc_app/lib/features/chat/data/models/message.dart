class Message {
  final String text;
  final bool isUser;
  const Message({required this.text, required this.isUser});
  factory Message.author(String text, {required bool isUser}) => Message(text: text, isUser: isUser);
}



