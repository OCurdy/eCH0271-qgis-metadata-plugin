"""Topic and subtopic category management for eCH-0271 metadata."""

from typing import Dict, Optional

from PyQt5.QtWidgets import QComboBox

from ..constants import SUBTOPIC_BY_TOPIC


class TopicCategoryManager:
    """Manages topic and subtopic category selection and filtering."""

    def __init__(self, translation_manager):
        """
        Initialize TopicCategoryManager.

        Args:
            translation_manager: Translation manager for localized strings
        """
        self.translation_manager = translation_manager

    def populate_subtopic_for_topic(
        self,
        subtopic_combobox: QComboBox,
        topic_code: str,
        default_subtopic: Optional[str] = None,
    ) -> None:
        """
        Filter and populate subtopic combobox for a selected topic.

        Behavior:
        - If default_subtopic=None (interactive change): reset to first item
        - If default_subtopic set (XML loading): select that item (even if orphaned)
        - Preserves orphaned subtopics when loading from XML

        Args:
            subtopic_combobox: QComboBox to populate
            topic_code: Selected topic category code
            default_subtopic: Subtopic to select after populate, or None to reset
        """
        # Get valid subtopics for this topic
        subtopics = SUBTOPIC_BY_TOPIC.get(topic_code, [])

        # Block signals to prevent cascading events
        subtopic_combobox.blockSignals(True)
        subtopic_combobox.clear()

        if subtopics:
            # Add all valid subtopics
            for subtopic_code in subtopics:
                translation = self.translation_manager.translate(
                    "subtopicCategories", subtopic_code, subtopic_code
                )
                subtopic_combobox.addItem(translation, subtopic_code)

            # Handle default selection or orphaned subtopic
            if default_subtopic:
                if default_subtopic not in subtopics:
                    # Preserve orphaned subtopic from XML
                    translation = self.translation_manager.translate(
                        "subtopicCategories", default_subtopic, default_subtopic
                    )
                    subtopic_combobox.addItem(translation, default_subtopic)

                # Select the subtopic (whether valid or orphaned)
                index = subtopic_combobox.findData(default_subtopic)
                if index >= 0:
                    subtopic_combobox.setCurrentIndex(index)
                else:
                    subtopic_combobox.setCurrentIndex(0)
            else:
                # No default: select first item
                subtopic_combobox.setCurrentIndex(0)
        else:
            # No subtopics for this topic - add placeholder
            placeholder = self.translation_manager.get_ui_string(
                "noSubtopicsAvailable", "No subtopics available"
            )
            subtopic_combobox.addItem(placeholder, "")

            # Preserve orphaned subtopic from XML if loading
            if default_subtopic:
                translation = self.translation_manager.translate(
                    "subtopicCategories", default_subtopic, default_subtopic
                )
                subtopic_combobox.addItem(translation, default_subtopic)

                index = subtopic_combobox.findData(default_subtopic)
                if index >= 0:
                    subtopic_combobox.setCurrentIndex(index)

        subtopic_combobox.blockSignals(False)

    def extract_topic_from_xml(
        self,
        identification_elem,
        topic_combobox: QComboBox,
        subtopic_combobox: QComboBox,
        namespaces: Dict,
    ) -> None:
        """
        Extract topic category from XML and populate both comboboxes.

        Args:
            identification_elem: MD_DataIdentification element
            topic_combobox: QComboBox for topic selection
            subtopic_combobox: QComboBox for subtopic selection
            namespaces: Dict of namespace prefixes
        """
        if identification_elem is None:
            return

        try:
            mri_ns = namespaces["mri"]
            che_ns = namespaces["che"]
            mcc_ns = namespaces["mcc"]

            # Find topic element
            topic_path = f".//{{{mri_ns}}}topicCategory/{{{mcc_ns}}}MD_TopicCategoryCode"
            topic_elem = identification_elem.find(topic_path)
            if topic_elem is not None and topic_elem.text:
                # Find and select topic in combobox
                index = topic_combobox.findData(topic_elem.text)
                if index >= 0:
                    topic_combobox.setCurrentIndex(index)

            # Find and extract subtopic
            subtopic_path = (
                f".//{{{che_ns}}}subTopicCategory/{{{che_ns}}}CHE_MD_SubTopicCategoryCode"
            )
            subtopic_elem = identification_elem.find(subtopic_path)
            subtopic_code = (
                subtopic_elem.get("codeListValue") if subtopic_elem is not None else None
            )

            # Populate subtopic combobox with filtering
            if topic_elem is not None and topic_elem.text:
                self.populate_subtopic_for_topic(
                    subtopic_combobox, topic_elem.text, default_subtopic=subtopic_code
                )

        except Exception as e:
            print(f"Error extracting topic category: {e}")

    def build_topic_xml(
        self,
        identification_parent,
        topic_code: str,
        q_func,
        namespaces: Dict,
    ) -> None:
        """
        Build topicCategory XML element.

        Args:
            identification_parent: Parent element (MD_DataIdentification)
            topic_code: Selected topic category code
            q_func: Qualified name function
            namespaces: Dict of namespace prefixes
        """
        if not topic_code:
            return

        try:
            topic_elem = identification_parent.find(f".//{{{namespaces['mri']}}}topicCategory")
            if topic_elem is None:
                topic_elem = __import__(
                    "xml.etree.ElementTree", fromlist=["SubElement"]
                ).SubElement(identification_parent, q_func("mri", "topicCategory"))

            # Clear and set new value
            topic_elem.clear()
            code_elem = __import__("xml.etree.ElementTree", fromlist=["SubElement"]).SubElement(
                topic_elem, q_func("mcc", "MD_TopicCategoryCode")
            )
            code_elem.text = topic_code

        except Exception as e:
            print(f"Error building topic XML: {e}")

    def build_subtopic_xml(
        self,
        identification_parent,
        subtopic_code: str,
        q_func,
        namespaces: Dict,
    ) -> None:
        """
        Build subTopicCategory XML element (eCH-0271 extension).

        Args:
            identification_parent: Parent element (MD_DataIdentification)
            subtopic_code: Selected subtopic category code
            q_func: Qualified name function
            namespaces: Dict of namespace prefixes
        """
        if not subtopic_code:
            return

        try:
            subtopic_elem = identification_parent.find(
                f".//{{{namespaces['che']}}}subTopicCategory"
            )
            if subtopic_elem is None:
                subtopic_elem = __import__(
                    "xml.etree.ElementTree", fromlist=["SubElement"]
                ).SubElement(identification_parent, q_func("che", "subTopicCategory"))

            # Clear and set new value
            subtopic_elem.clear()
            code_elem = __import__("xml.etree.ElementTree", fromlist=["SubElement"]).SubElement(
                subtopic_elem, q_func("che", "CHE_MD_SubTopicCategoryCode")
            )
            code_elem.set(
                "codeList",
                "http://www.opengis.net/gml/3.2.1/profiles/gmlsfProfile/1.0.0/gmlsf.xsd#CHE_MD_SubTopicCategoryCode",
            )
            code_elem.set("codeListValue", subtopic_code)

        except Exception as e:
            print(f"Error building subtopic XML: {e}")
