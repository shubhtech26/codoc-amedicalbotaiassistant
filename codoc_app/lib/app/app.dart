import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'router.dart';
import 'theme/app_theme.dart';

class CodocApp extends StatelessWidget {
  const CodocApp({super.key});

  @override
  Widget build(BuildContext context) {
    return ProviderScope(
      child: MaterialApp.router(
        title: 'CoDoc',
        theme: AppTheme.light,
        darkTheme: AppTheme.dark,
        routerConfig: createRouter(),
      ),
    );
  }
}



