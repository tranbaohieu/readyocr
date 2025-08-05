import os
import tempfile

from PIL import Image

from readyocr.entities.bbox import SpatialObject
from readyocr.entities.children_mixin import ChildrenMixin
from readyocr.entities.entity_list import EntityList
import atexit


class Page(SpatialObject, ChildrenMixin):
    """
    Creates a new document, ideally representing a single item in the dataset.

    :param page_number: Page number in the document linked to this Page object
    :type page_number: int
    :param width: Width of page, in pixels
    :type width: float
    :param height: Height of page, in pixels
    :type height: float
    :param children: Child entities in the Page
    :type children: List
    """

    def __init__(
        self,
        page_number: int,
        width: int,
        height: int,
        source: str = None,
        image: Image = None,
        metadata: dict = {},
    ):
        self.page_number = page_number
        super().__init__(width=width, height=height)
        self.source = source
        # self.image = image
        self._image_file = None
        self._children = EntityList()
        self.metadata = metadata

        # Create a temporary file to save the image
        if image:
            self._set_image(image)

        # Register the delete_image_file method to be called at exit
        atexit.register(self.delete_image_file)

    @property
    def image(self):
        # Load the image directly from the file when needed
        if self._image_file:
            return Image.open(self._image_file.name)
        return None


    def delete_image_file(self):
        # Delete the temporary image file
        if self._image_file and os.path.isfile(self._image_file.name):
            print('delete image file', self._image_file.name)
            os.remove(self._image_file.name)

    @image.setter
    def image(self, new_image):
        self._set_image(new_image)

    def _set_image(self, new_image):
        # Check if old file exists and remove
        if self._image_file:
            os.remove(self._image_file.name)
        # Create a temporary file with page_number in the name
        self._image_file = tempfile.NamedTemporaryFile(suffix=".png", delete=False)

        print('create image file', self._image_file.name)
        
        # Save the provided image to the file
        new_image.save(self._image_file.name)

    def __repr__(self):
        return os.linesep.join(
            [
                f"Page(page_number: {self.page_number}, width: {self.width}, height: {self.height})",
                f"Children - {len(self.children)}",
            ]
        )

    def export_json(self):
        response = {
            "pageNumber": self.page_number,
            "dimension": {"width": self.width, "height": self.height},
            "entities": [x.export_json() for x in self.descendants],
        }
        if self.source:
            response["source"] = self.source

        return response
