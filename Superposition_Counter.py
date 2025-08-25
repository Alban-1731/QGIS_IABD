"""
Model exported as python.
Name : Nombre de superposition
Group : CBD66
With QGIS : 34005
Written by : Alban Dumont
Firm : GEODE
Version : 1.0
Date : 15/07/2025
"""

from qgis.core import (
    QgsProcessing, QgsProcessingAlgorithm, QgsProcessingMultiStepFeedback,
    QgsProcessingParameterVectorLayer, QgsProcessingParameterField,
    QgsProcessingParameterMultipleLayers, QgsProcessingParameterFeatureSink,
    QgsProcessingParameterString, QgsField, QgsFeature, QgsCoordinateReferenceSystem
)
from PyQt5.QtCore import QMetaType
import processing

#Ce script compte le nombre d'entité des couches superposées (sélectionnées par l'utilisateur)
#à la couche de base (aussi sélectionnée par l'utilisateur)
#Si le CRS n'est pas le même, le script le reprojette

class NombreDeSuperposition(QgsProcessingAlgorithm):
    
    def initAlgorithm(self, config=None):
        # Ajout des paramètres pour l'algorithme
        self.addParameter(QgsProcessingParameterVectorLayer(
            'couche_de_base', 'Couche de base', types=[QgsProcessing.TypeVectorPolygon], defaultValue=None))
        # Champ existant pour stocker les résultats
        self.addParameter(QgsProcessingParameterField(
            'champ_existant', "Sélectionnner un champ déjà existant pour les résultats", parentLayerParameterName='couche_de_base',
            type=QgsProcessingParameterField.Any, allowMultiple=False, optional=True))
        # Nouveau nom de champ pour stocker les résultats
        self.addParameter(QgsProcessingParameterString(
            'nouveau_champ', "Soit entre le nom d'un nouveau champ", optional=True))
        # Couches à comparer pour les superpositions
        self.addParameter(QgsProcessingParameterMultipleLayers(
            'test', 'Sélectionner les couches qui serviront au calcul de superposition', layerType=QgsProcessing.TypeVector, defaultValue=None))

    def shortHelpString(self):
        return """<html>
        <body>
            <p>Ce script compte le nombre de nombre d'entités intersectantes issues des couches superposées (sélectionnées par l'utilisateur) avec la couche de base (également sélectionnée par l'utilisateur).</p>
            <p>Si le système de coordonnées de référence (CRS) des couches n'est pas le même, le script les reprojette automatiquement pour correspondre au CRS de la couche de base.</p>
            <h3>Paramètres d'entrée:</h3>
            <ul>
                <li><strong>Couche de base</strong>: La couche de référence pour laquelle le nombre de superpositions sera calculé.</li>
                <li><strong>Un champ existant ou un nouveau champs doit être obligatoirmenet choisi pour les résultats</strong>. S'il est choisi parmi les existants, il sera mis à jour sinon il sera créé.</li>
                <li><strong>Nouveau nom de champ pour les résultats</strong>: Le nom d'un nouveau champ qui sera créé pour stocker les résultats.</li>
                <li><strong>Couches superposées </strong> (polygones, lignes ou point): à la couche de base pour calculer le nombre superpositions par polygone.</li>
            </ul>
            <p>Assurez-vous de fournir soit un champ existant soit un nouveau nom de champ pour stocker les résultats.</p>
        </body>
        </html>"""
        
        
    def processAlgorithm(self, parameters, context, model_feedback):
        # Initialisation du feedback pour l'utilisateur
        feedback = QgsProcessingMultiStepFeedback(1, model_feedback)
        results = {}
        # Récupération de la couche de base
        base_layer = self.parameterAsVectorLayer(parameters, 'couche_de_base', context)
        
        if base_layer is None:
            feedback.reportError("La couche de base n'est pas valide.")
            return results
        
        # Sauvegarde des entités sélectionnées
        selected_features = base_layer.selectedFeatureIds()
        base_layer.removeSelection()
        
        # Récupération des noms de champs pour les résultats
        champ_existant = self.parameterAsString(parameters, 'champ_existant', context)
        nouveau_champ = self.parameterAsString(parameters, 'nouveau_champ', context)
        
        if not champ_existant and not nouveau_champ:
            feedback.reportError("Un champ existant ou un nouveau nom de champ doit être fourni.")
            return results
        if champ_existant and nouveau_champ:
            feedback.reportError("Seul un champ existant ou un nouveau nom de champ doit être fourni, pas les deux.")
            return results
        if champ_existant:
            field_name = champ_existant
        else:
            field_name = nouveau_champ
            
        # Récupération des couches à comparer
        theme_layers = self.parameterAsLayerList(parameters, 'test', context)
        base_crs = base_layer.crs()
        
        # Liste pour stocker les couches traitées
        processed_layers = []
        
        # Reprojection des couches si nécessaire
        for layer in theme_layers:
            if layer is None:
                continue
            if layer.crs() != base_crs:
                feedback.pushInfo(f"Reprojection de la couche {layer.name()} vers le CRS de la couche de base.")
                # Utilisation de l'algorithme de reprojection de QGIS
                reprojected_layer = processing.run("native:reprojectlayer", {
                    'INPUT': layer,
                    'TARGET_CRS': base_crs,
                    'OUTPUT': 'memory:'
                })['OUTPUT']
                processed_layers.append(reprojected_layer)
            else:
                processed_layers.append(layer)
        try:
            
            # Ajout d'un nouveau champ si nécessaire
            if field_name not in [field.name() for field in base_layer.fields()]:
                base_layer.startEditing()
                field = QgsField()
                field.setName(field_name)
                field.setType(QMetaType.Int)
                res = base_layer.dataProvider().addAttributes([field])
                if not res:
                    raise Exception("Échec de l'ajout du nouveau champ.")
                base_layer.updateFields()
                base_layer.commitChanges()
                
            # Mise à jour des entités avec le nombre de superpositions
            base_layer.startEditing()
            idx = base_layer.fields().indexFromName(field_name)
            if idx == -1:
                raise Exception("Le champ n'a pas été trouvé.")
                
            # Parcours tous les entités de la couche de base
            for feat in base_layer.getFeatures():
                geom_base = feat.geometry()
                count = 0
                # Parcours toutes les couches superposées sélectionnées par l'utilisateur'
                for layer in processed_layers:
                    # Pour toutes les entités de la couche superposée
                    for other_feat in layer.getFeatures():
                        # Si intersect augemente le compteur de 1
                        if geom_base.intersects(other_feat.geometry()):
                            count += 1
                            break
                print(f"Mise à jour de l'entité {feat.id()} avec la valeur {count}.")
                feat[field_name] = count
                base_layer.updateFeature(feat)
                
            base_layer.commitChanges()
            
        except Exception as e:
            feedback.reportError(f"Une erreur est survenue: {e}")
            base_layer.rollBack()
            
        # Restauration des entités sélectionnées
        if selected_features:
            base_layer.selectByIds(selected_features)
        
        return results
    def name(self):
        return 'Nombre de superposition'
    def displayName(self):
        return 'Nombre de superposition'
    def group(self):
        return 'CBD66'
    def groupId(self):
        return 'CBD66'
    def createInstance(self):
        return NombreDeSuperposition()