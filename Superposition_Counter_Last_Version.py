"""
Model exported as python.
Name : Nombre de superposition
Group : CBD66
With QGIS : 34005
"""

from qgis.core import QgsProcessing
from qgis.core import QgsProcessingAlgorithm
from qgis.core import QgsProcessingMultiStepFeedback
from qgis.core import QgsProcessingParameterVectorLayer
from qgis.core import QgsProcessingParameterField
from qgis.core import QgsProcessingParameterVectorTileWriterLayers
from qgis.core import QgsProcessingParameterMultipleLayers
from qgis.core import QgsProcessingParameterFeatureSink
from qgis.core import QgsProcessingParameterDefinition
import processing


class NombreDeSuperposition(QgsProcessingAlgorithm):
    def initAlgorithm(self, config=None):
        self.addParameter(QgsProcessingParameterVectorLayer('couche_de_base', 'Couche de base', types=[QgsProcessing.TypeVectorPolygon], defaultValue=None))
        param = QgsProcessingParameterField('nom_du_champs_denjeux_supposs', "Nom du champs d'enjeux supposés", type=QgsProcessingParameterField.Numeric, parentLayerParameterName='couche_de_base', allowMultiple=False, defaultValue='Nbre_Enjeux')
        param.setFlags(param.flags() | QgsProcessingParameterDefinition.FlagAdvanced)
        self.addParameter(param)
        self.addParameter(QgsProcessingParameterMultipleLayers('test', 'Couches à comparer', layerType=QgsProcessing.TypeVector, defaultValue=None))
        self.addParameter(QgsProcessingParameterFeatureSink('Sortie', 'Sortie', type=QgsProcessing.TypeVectorAnyGeometry, createByDefault=True, defaultValue=None))

    def processAlgorithm(self, parameters, context, model_feedback):
        feedback = QgsProcessingMultiStepFeedback(1, model_feedback)
        results = {}

        base_layer = self.parameterAsVectorLayer(parameters, 'couche_de_base', context)
        if base_layer is None:
            feedback.reportError("La couche de base n'est pas valide.")
            return {}

        # Sauvegarder les entités sélectionnées
        selected_features = base_layer.selectedFeatureIds()

        # Désélectionner toutes les entités de la couche de base
        base_layer.removeSelection()

        field_name = self.parameterAsString(parameters, 'nom_du_champs_denjeux_supposs', context)
        theme_layers = self.parameterAsLayerList(parameters, 'test', context)

        if field_name not in [field.name() for field in base_layer.fields()]:
            base_layer.startEditing()
            base_layer.addAttribute(QgsField(field_name, QVariant.Int))
            base_layer.commitChanges()

        base_layer.startEditing()
        for feat in base_layer.getFeatures():
            geom_base = feat.geometry()
            count = 0

            for layer in theme_layers:
                if layer is None:
                    continue
                for other_feat in layer.getFeatures():
                    if geom_base.intersects(other_feat.geometry()):
                        count += 1
                        break

            feat[field_name] = count
            base_layer.updateFeature(feat)
        base_layer.commitChanges()

        # Resélectionner les entités qui étaient sélectionnées au début
        if selected_features:
            base_layer.selectByIds(selected_features)

        results['Sortie'] = base_layer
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