import 'package:cloud_firestore/cloud_firestore.dart';
import 'package:firebase_core/firebase_core.dart';
import 'package:flutter/material.dart';

import 'firebase_options.dart';

// 1) Le démarrage : on relie l'application à Firebase, puis on l'affiche.
Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await Firebase.initializeApp(options: firebaseOptions);
  runApp(const PresenceApp());
}

// 2) L'application : son titre, ses couleurs et son premier écran.
class PresenceApp extends StatelessWidget {
  const PresenceApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Suivi des présences',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(colorSchemeSeed: Colors.indigo),
      home: const ChoixSeancePage(),
    );
  }
}

// 3) Un élément d'une liste : son id Firestore et le texte affiché.
class Choix {
  final String id;
  final String libelle;

  const Choix(this.id, this.libelle);
}

// 4) Lire une collection Firestore et la transformer en liste triée de Choix.
Future<List<Choix>> lireCollection(
  String collection,
  String Function(Map<String, dynamic> donnees) texte,
) async {
  final resultat = await FirebaseFirestore.instance.collection(collection).get();
  final liste = [
    for (final document in resultat.docs) Choix(document.id, texte(document.data())),
  ];
  liste.sort((a, b) => a.libelle.compareTo(b.libelle));
  return liste;
}

// 5) L'écran « Choisir la séance » : 3 listes et le bouton Continuer.
class ChoixSeancePage extends StatefulWidget {
  const ChoixSeancePage({super.key});

  @override
  State<ChoixSeancePage> createState() => _ChoixSeancePageState();
}

class _ChoixSeancePageState extends State<ChoixSeancePage> {
  late Future<List<List<Choix>>> _donnees;
  Choix? _prof;
  Choix? _classe;
  Choix? _matiere;

  @override
  void initState() {
    super.initState();
    _donnees = _charger();
  }

  // Lire les 3 collections en même temps.
  Future<List<List<Choix>>> _charger() {
    return Future.wait([
      lireCollection('profs', (d) => '${d['prenom'] ?? ''} ${d['nom'] ?? ''}'.trim()),
      lireCollection('classes', (d) => '${d['nom'] ?? ''}'),
      lireCollection('matieres', (d) => '${d['nom'] ?? ''}'),
    ]);
  }

  // Vrai seulement si les 3 choix sont faits.
  bool get _toutEstChoisi => _prof != null && _classe != null && _matiere != null;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Choisir la séance')),
      body: FutureBuilder<List<List<Choix>>>(
        future: _donnees,
        builder: (context, etat) {
          // a) Pendant la lecture : une roue qui tourne.
          if (etat.connectionState != ConnectionState.done) {
            return const Center(child: CircularProgressIndicator());
          }
          // b) En cas d'erreur : un message clair et un bouton Réessayer.
          if (etat.hasError) {
            return Center(
              child: Padding(
                padding: const EdgeInsets.all(24),
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Text('Impossible de lire Firestore :\n${etat.error}', textAlign: TextAlign.center),
                    const SizedBox(height: 16),
                    FilledButton(
                      onPressed: () => setState(() => _donnees = _charger()),
                      child: const Text('Réessayer'),
                    ),
                  ],
                ),
              ),
            );
          }
          // c) Les données sont là : on affiche les 3 listes.
          final profs = etat.data![0];
          final classes = etat.data![1];
          final matieres = etat.data![2];
          return ListView(
            padding: const EdgeInsets.all(24),
            children: [
              _liste('Professeur', Icons.person, profs, (c) => setState(() => _prof = c)),
              const SizedBox(height: 16),
              _liste('Classe', Icons.groups, classes, (c) => setState(() => _classe = c)),
              const SizedBox(height: 16),
              _liste('Matière', Icons.menu_book, matieres, (c) => setState(() => _matiere = c)),
              const SizedBox(height: 32),
              FilledButton(
                // null = bouton désactivé (gris) tant que les 3 choix ne sont pas faits.
                onPressed: _toutEstChoisi ? _continuer : null,
                child: const Text('Continuer'),
              ),
            ],
          );
        },
      ),
    );
  }

  // Une liste déroulante.
  Widget _liste(String titre, IconData icone, List<Choix> choix, ValueChanged<Choix?> quandOnChoisit) {
    return DropdownButtonFormField<Choix>(
      decoration: InputDecoration(
        labelText: titre,
        prefixIcon: Icon(icone),
        border: const OutlineInputBorder(),
      ),
      items: [
        for (final c in choix) DropdownMenuItem(value: c, child: Text(c.libelle)),
      ],
      onChanged: quandOnChoisit,
    );
  }

  // Le bouton Continuer : on passe à l'écran suivant avec les 3 choix.
  void _continuer() {
    Navigator.push(
      context,
      MaterialPageRoute(
        builder: (_) => SeanceChoisiePage(prof: _prof!, classe: _classe!, matiere: _matiere!),
      ),
    );
  }
}

// 6) L'écran suivant (provisoire) : il affiche les 3 choix.
//    La prise des photos sera ajoutée ici dans KAN-49.
class SeanceChoisiePage extends StatelessWidget {
  final Choix prof;
  final Choix classe;
  final Choix matiere;

  const SeanceChoisiePage({
    super.key,
    required this.prof,
    required this.classe,
    required this.matiere,
  });

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Séance choisie')),
      body: ListView(
        padding: const EdgeInsets.all(24),
        children: [
          ListTile(leading: const Icon(Icons.person), title: const Text('Professeur'), subtitle: Text(prof.libelle)),
          ListTile(leading: const Icon(Icons.groups), title: const Text('Classe'), subtitle: Text(classe.libelle)),
          ListTile(leading: const Icon(Icons.menu_book), title: const Text('Matière'), subtitle: Text(matiere.libelle)),
          const SizedBox(height: 24),
          const Text('Prochaine étape : prendre les photos (KAN-49).', textAlign: TextAlign.center),
        ],
      ),
    );
  }
}