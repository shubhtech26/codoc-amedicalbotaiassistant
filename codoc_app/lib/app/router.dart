import 'package:go_router/go_router.dart';
import 'package:codoc_app/features/chat/presentation/pages/chat_page.dart';

GoRouter createRouter() => GoRouter(
      routes: [
        GoRoute(
          path: '/',
          builder: (ctx, state) => const ChatPage(),
          routes: const [],
        ),
      ],
    );


