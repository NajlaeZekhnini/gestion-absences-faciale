import 'dart:typed_data';

import 'package:cloud_firestore/cloud_firestore.dart';
import 'package:firebase_core/firebase_core.dart';
import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';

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
        builder: (_) => PhotosPage(prof: _prof!, classe: _classe!, matiere: _matiere!),
      ),
    );
  }
}

// 6) L'écran des photos (KAN-49) : prendre 1 à 3 photos, puis les envoyer.
const int nbPhotosMax = 3;
const int tailleMax = 900 * 1024; // la même limite que dans firestore.rules (900 Ko)

class PhotosPage extends StatefulWidget {
  final Choix prof;
  final Choix classe;
  final Choix matiere;

  const PhotosPage({
    super.key,
    required this.prof,
    required this.classe,
    required this.matiere,
  });

  @override
  State<PhotosPage> createState() => _PhotosPageState();
}

class _PhotosPageState extends State<PhotosPage> {
  final List<Uint8List> _photos = [];
  bool _envoiEnCours = false;

  // Prendre une photo (caméra) ou en choisir une (galerie / fichier sur PC).
  Future<void> _ajouterPhoto(ImageSource source) async {
    final photo = await ImagePicker().pickImage(
      source: source,
      maxWidth: 1600,
      maxHeight: 1600,
      imageQuality: 70,
    );
    if (photo == null) return; // le prof a annulé
    final octets = await photo.readAsBytes();
    if (!mounted) return;
    if (octets.length > tailleMax) {
      _message('Photo trop lourde (plus de 900 Ko). Choisissez-en une autre.');
      return;
    }
    setState(() => _photos.add(octets));
  }

  // Envoyer : 1) les photos, 2) la séance avec le statut en_attente.
  Future<void> _envoyer() async {
    setState(() => _envoiEnCours = true);
    try {
      final seance = FirebaseFirestore.instance.collection('seances').doc();
      for (var numero = 1; numero <= _photos.length; numero++) {
        await seance.collection('photos').doc('$numero').set({
          'image': Blob(_photos[numero - 1]),
        });
      }
      await seance.set({
        'profId': widget.prof.id,
        'classeId': widget.classe.id,
        'matiereId': widget.matiere.id,
        'statut': 'en_attente',
        'creeLe': FieldValue.serverTimestamp(),
      });
      if (!mounted) return;
      Navigator.pushReplacement(
        context,
        MaterialPageRoute(builder: (_) => ResultatPage(seanceId: seance.id)),
      );
    } catch (erreur) {
      if (!mounted) return;
      _message("L'envoi a échoué : $erreur");
      setState(() => _envoiEnCours = false);
    }
  }

  void _message(String texte) {
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(texte)));
  }

  @override
  Widget build(BuildContext context) {
    final peutAjouter = _photos.length < nbPhotosMax && !_envoiEnCours;
    return Scaffold(
      appBar: AppBar(title: const Text('Photos de la classe')),
      body: ListView(
        padding: const EdgeInsets.all(24),
        children: [
          // a) Le rappel des 3 choix
          Text('${widget.prof.libelle} · ${widget.classe.libelle} · ${widget.matiere.libelle}',
              style: Theme.of(context).textTheme.titleMedium),
          const SizedBox(height: 16),
          // b) Les 2 boutons pour ajouter une photo
          Row(
            children: [
              Expanded(
                child: OutlinedButton.icon(
                  onPressed: peutAjouter ? () => _ajouterPhoto(ImageSource.camera) : null,
                  icon: const Icon(Icons.photo_camera),
                  label: const Text('Prendre une photo'),
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: OutlinedButton.icon(
                  onPressed: peutAjouter ? () => _ajouterPhoto(ImageSource.gallery) : null,
                  icon: const Icon(Icons.photo_library),
                  label: const Text('Choisir une photo'),
                ),
              ),
            ],
          ),
          const SizedBox(height: 8),
          Text('${_photos.length} / $nbPhotosMax photo(s)', textAlign: TextAlign.center),
          const SizedBox(height: 16),
          // c) Les photos ajoutées, avec une croix pour en retirer une
          Wrap(
            spacing: 12,
            runSpacing: 12,
            children: [
              for (var i = 0; i < _photos.length; i++)
                Stack(
                  children: [
                    ClipRRect(
                      borderRadius: BorderRadius.circular(8),
                      child: Image.memory(_photos[i], width: 150, height: 150, fit: BoxFit.cover),
                    ),
                    Positioned(
                      right: 0,
                      top: 0,
                      child: IconButton.filled(
                        onPressed: _envoiEnCours ? null : () => setState(() => _photos.removeAt(i)),
                        icon: const Icon(Icons.close),
                      ),
                    ),
                  ],
                ),
            ],
          ),
          const SizedBox(height: 32),
          // d) Le bouton Envoyer : actif seulement s'il y a au moins 1 photo
          FilledButton.icon(
            onPressed: _photos.isNotEmpty && !_envoiEnCours ? _envoyer : null,
            icon: _envoiEnCours
                ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2))
                : const Icon(Icons.send),
            label: Text(_envoiEnCours ? 'Envoi en cours...' : 'Envoyer'),
          ),
        ],
      ),
    );
  }
}

// 7) L'écran du résultat : il écoute la séance et s'actualise tout seul.
class ResultatPage extends StatelessWidget {
  final String seanceId;

  const ResultatPage({super.key, required this.seanceId});

  @override
  Widget build(BuildContext context) {
    final seance = FirebaseFirestore.instance.collection('seances').doc(seanceId);
    return Scaffold(
      appBar: AppBar(title: const Text('Résultat de la séance')),
      body: StreamBuilder<DocumentSnapshot<Map<String, dynamic>>>(
        stream: seance.snapshots(),
        builder: (context, etat) {
          final donnees = etat.data?.data();
          final statut = donnees?['statut'] ?? 'en_attente';

          // a) Le desktop a fini : on affiche le résultat.
          if (statut == 'traitee') {
            final resultat = Map<String, dynamic>.from(donnees?['resultat'] ?? {});
            final absents = List<String>.from(
              (resultat['absents'] ?? []).map((nom) => '$nom'),
            );
            return ListView(
              padding: const EdgeInsets.all(24),
              children: [
                const Icon(Icons.check_circle, color: Colors.green, size: 64),
                const SizedBox(height: 12),
                Text('Présents : ${resultat['nbPresents'] ?? '?'}',
                    textAlign: TextAlign.center, style: Theme.of(context).textTheme.headlineSmall),
                Text('Absents : ${resultat['nbAbsents'] ?? absents.length}',
                    textAlign: TextAlign.center, style: Theme.of(context).textTheme.titleMedium),
                if (resultat['nonReconnus'] != null)
                  Text('Visages non reconnus : ${resultat['nonReconnus']}', textAlign: TextAlign.center),
                const Divider(height: 32),
                for (final nom in absents)
                  ListTile(leading: const Icon(Icons.person_off), title: Text(nom)),
                if (absents.isEmpty) const Text('Aucun absent.', textAlign: TextAlign.center),
              ],
            );
          }

          // b) Le desktop a eu un problème : un message clair.
          if (statut == 'erreur') {
            return Center(
              child: Padding(
                padding: const EdgeInsets.all(24),
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    const Icon(Icons.error, color: Colors.red, size: 64),
                    const SizedBox(height: 12),
                    Text("La séance n'a pas pu être traitée.\n${donnees?['erreur'] ?? ''}",
                        textAlign: TextAlign.center),
                  ],
                ),
              ),
            );
          }

          // c) Sinon (en_attente ou en_cours) : on attend.
          return Center(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                const CircularProgressIndicator(),
                const SizedBox(height: 16),
                Text(statut == 'en_cours'
                    ? 'Reconnaissance en cours...'
                    : "Photos envoyées. En attente de l'ordinateur..."),
              ],
            ),
          );
        },
      ),
    );
  }
}