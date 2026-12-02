function Size(width = 80, height = 60) {
  this.width = width;
  this.height = height;
}

Size.prototype.resize = function (newWidth, newHeight) {
  this.width = newWidth;
  this.height = newHeight;
};

function Position(x = 0, y = 0) {
  this.x = x;
  this.y = y;
}

Position.prototype.move = function (newX, newY) {
  this.x = newX;
  this.y = newY;
};

class ProgramWindow {
  constructor() {
    this.screenSize = new Size(800, 600);
    this.size = new Size();
    this.position = new Position();
  }

  resize(newSize) {
    const maxW = this.screenSize.width - this.position.x;
    const maxH = this.screenSize.height - this.position.y;
    this.size.resize(Math.min(Math.max(newSize.width, 1), maxW), Math.min(Math.max(newSize.height, 1), maxH));
  }

  move(newPosition) {
    const maxX = this.screenSize.width - this.size.width;
    const maxY = this.screenSize.height - this.size.height;
    this.position.move(Math.min(Math.max(newPosition.x, 0), maxX), Math.min(Math.max(newPosition.y, 0), maxY));
  }
}

function changeWindow(programWindow) {
  programWindow.resize(new Size(400, 300));
  programWindow.move(new Position(100, 150));
  return programWindow;
}
